from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.usefixtures("tables")

AUTOMATIC = {"language": None, "script": None}


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def new_reader(client: TestClient) -> dict[str, str]:
    """A new guest's headers."""
    token = client.post("/v1/readers").json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_everyone_starts_on_automatic(client: TestClient) -> None:
    response = client.get("/v1/me", headers=new_reader(client))

    assert response.status_code == 200
    assert response.json() == AUTOMATIC


def test_both_settings_can_change_together(client: TestClient) -> None:
    reader = new_reader(client)
    chosen = {"language": "hi-IN", "script": "latin"}

    response = client.patch("/v1/me", headers=reader, json=chosen)

    assert response.status_code == 200
    assert response.json() == chosen
    assert client.get("/v1/me", headers=reader).json() == chosen


@pytest.mark.parametrize(
    ("change", "after"),
    [
        ({"language": "ta-IN"}, {"language": "ta-IN", "script": "latin"}),
        ({"script": "native"}, {"language": "hi-IN", "script": "native"}),
        ({"language": None}, {"language": None, "script": "latin"}),
        ({"script": None}, {"language": "hi-IN", "script": None}),
        (AUTOMATIC, AUTOMATIC),
        ({}, {"language": "hi-IN", "script": "latin"}),
    ],
)
def test_a_change_keeps_what_was_left_out(
    client: TestClient, change: dict[str, str | None], after: dict[str, str | None]
) -> None:
    reader = new_reader(client)
    client.patch("/v1/me", headers=reader, json={"language": "hi-IN", "script": "latin"})

    response = client.patch("/v1/me", headers=reader, json=change)

    assert response.status_code == 200
    assert response.json() == after
    assert client.get("/v1/me", headers=reader).json() == after


@pytest.mark.parametrize(
    "language",
    [
        "bn-IN",
        "en-IN",
        "gu-IN",
        "hi-IN",
        "kn-IN",
        "ml-IN",
        "mr-IN",
        "od-IN",
        "pa-IN",
        "ta-IN",
        "te-IN",
    ],
)
def test_every_language_we_promise_can_be_chosen(client: TestClient, language: str) -> None:
    response = client.patch("/v1/me", headers=new_reader(client), json={"language": language})

    assert response.status_code == 200
    assert response.json()["language"] == language


@pytest.mark.parametrize(
    ("change", "wrong"),
    [
        # Saaras understands Urdu, but Bulbul cannot speak it
        ({"language": "ur-IN"}, "language"),
        # Some of Sarvam's other services call Odia this
        ({"language": "or-IN"}, "language"),
        ({"language": "HI-in"}, "language"),
        ({"language": ""}, "language"),
        ({"language": 7}, "language"),
        ({"script": "roman"}, "script"),
        ({"script": ["latin"]}, "script"),
        ({"language": "secret", "script": "secret"}, "language, script"),
        # One good value does not save the other
        ({"language": "ta-IN", "script": "secret"}, "script"),
    ],
)
def test_a_wrong_value_changes_nothing(
    client: TestClient, change: dict[str, object], wrong: str
) -> None:
    reader = new_reader(client)
    before = {"language": "hi-IN", "script": "latin"}
    client.patch("/v1/me", headers=reader, json=before)

    response = client.patch("/v1/me", headers=reader, json=change)

    assert response.status_code == 422
    # The whole answer, so it never repeats what was sent
    assert response.json() == {
        "error": {
            "code": "invalid_input",
            "message": f"Something is missing or wrong: {wrong}.",
            "retry": False,
        }
    }
    assert client.get("/v1/me", headers=reader).json() == before


@pytest.mark.parametrize("body", [b"", b"{", b"[]", b'"hi-IN"', b"null"])
def test_a_body_that_is_not_settings_is_refused(client: TestClient, body: bytes) -> None:
    headers = new_reader(client) | {"Content-Type": "application/json"}

    response = client.patch("/v1/me", headers=headers, content=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer not-a-real-token"}])
@pytest.mark.parametrize("method", ["GET", "PATCH"])
def test_settings_need_a_token(client: TestClient, method: str, headers: dict[str, str]) -> None:
    body = {"language": "hi-IN"} if method == "PATCH" else None

    response = client.request(method, "/v1/me", headers=headers, json=body)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_readers_never_share_settings(client: TestClient) -> None:
    first, second = new_reader(client), new_reader(client)
    client.patch("/v1/me", headers=first, json={"language": "hi-IN", "script": "latin"})

    assert client.get("/v1/me", headers=second).json() == AUTOMATIC

    client.patch("/v1/me", headers=second, json={"language": "ta-IN"})

    assert client.get("/v1/me", headers=first).json() == {"language": "hi-IN", "script": "latin"}
    assert client.get("/v1/me", headers=second).json() == {"language": "ta-IN", "script": None}


def test_an_id_in_the_body_cannot_reach_another_reader(client: TestClient) -> None:
    other = client.post("/v1/readers").json()
    reader = new_reader(client)

    client.patch(
        "/v1/me",
        headers=reader,
        json={"id": other["reader_id"], "reader_id": other["reader_id"], "language": "hi-IN"},
    )

    theirs = client.get("/v1/me", headers={"Authorization": f"Bearer {other['token']}"})
    assert theirs.json() == AUTOMATIC
    assert client.get("/v1/me", headers=reader).json()["language"] == "hi-IN"
