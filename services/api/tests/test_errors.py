from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from app.core.errors import ApiError, add_error_handlers
from app.main import app as real_app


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
