from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from app.core.errors import ApiError, add_error_handlers
from app.core.logs import SafeFormatter
from app.main import app as real_app

PRIVATE = "my private words"


class Note(BaseModel):
    title: str
    pages: int


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A small app with endpoints that fail in each way."""
    app = FastAPI()
    add_error_handlers(app)

    @app.get("/too-long")
    async def too_long() -> None:
        raise ApiError(413, "audio_too_long", "Keep recordings under 3 minutes.")

    @app.get("/sarvam")
    async def sarvam() -> None:
        raise ApiError(503, "sarvam_unavailable", "Please try again.", retry=True)

    @app.get("/private")
    async def private() -> None:
        raise HTTPException(401, headers={"WWW-Authenticate": "Bearer"})

    @app.get("/broken")
    async def broken() -> None:
        raise ValueError(PRIVATE)

    @app.get("/half-sent")
    async def half_sent() -> StreamingResponse:
        def parts() -> Iterator[str]:
            yield "half"
            raise ValueError(PRIVATE)

        return StreamingResponse(parts())

    @app.get("/busy")
    async def busy() -> None:
        raise HTTPException(503)

    @app.post("/notes")
    async def add_note(note: Note) -> None: ...

    with TestClient(app) as test_client:
        yield test_client


def test_our_own_error_matches_the_contract(client: TestClient) -> None:
    response = client.get("/too-long")

    assert response.status_code == 413
    assert response.json() == {
        "error": {
            "code": "audio_too_long",
            "message": "Keep recordings under 3 minutes.",
            "retry": False,
        }
    }


def test_an_error_can_say_that_trying_again_may_help(client: TestClient) -> None:
    response = client.get("/sarvam")

    assert response.status_code == 503
    assert response.json()["error"]["retry"] is True


def test_fastapi_unauthorized_keeps_its_headers(client: TestClient) -> None:
    response = client.get("/private")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_wrong_input_names_the_fields_but_never_repeats_them(client: TestClient) -> None:
    response = client.post("/notes", json={"pages": "my private words"})

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "invalid_input",
            "message": "Something is missing or wrong: title, pages.",
            "retry": False,
        }
    }
    assert "my private words" not in response.text


def test_broken_json_is_invalid_input(client: TestClient) -> None:
    response = client.post(
        "/notes", content="{broken", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 422
    assert response.json()["error"] == {
        "code": "invalid_input",
        "message": "Something is missing or wrong.",
        "retry": False,
    }


@pytest.mark.parametrize(("path", "status"), [("/broken", 500), ("/busy", 503)])
def test_our_own_failure_uses_the_format(client: TestClient, path: str, status: int) -> None:
    response = client.get(path)

    assert response.status_code == status
    assert response.json() == {
        "error": {
            "code": "server_error",
            "message": "Something went wrong. Try again.",
            "retry": True,
        }
    }


def test_a_crash_is_logged(client: TestClient, caplog: pytest.LogCaptureFixture) -> None:
    client.get("/broken")

    crash = next(record for record in caplog.records if record.name == "app.core.errors")
    assert crash.exc_info is not None
    assert PRIVATE not in SafeFormatter().format(crash)


def test_a_crash_halfway_through_an_answer_is_not_hidden(client: TestClient) -> None:
    with pytest.raises(ValueError, match=PRIVATE):
        client.get("/half-sent")


def test_a_browser_can_read_a_crash_in_the_real_app(monkeypatch: pytest.MonkeyPatch) -> None:
    async def broken(*_: object) -> None:
        raise ValueError

    monkeypatch.setattr("app.services.readers.create", broken)
    origin = "http://localhost:8081"

    with TestClient(real_app) as client:
        response = client.post("/v1/readers", headers={"Origin": origin})

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "server_error"
    assert response.headers["access-control-allow-origin"] == origin


def test_the_real_app_uses_the_format_for_unknown_addresses() -> None:
    with TestClient(real_app) as client:
        response = client.get("/nothing-here")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "We couldn't find that.", "retry": False}
    }


def test_the_real_app_uses_the_format_for_the_wrong_method() -> None:
    with TestClient(real_app) as client:
        response = client.post("/health")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "invalid_input"
    assert response.headers["Allow"] == "GET"
