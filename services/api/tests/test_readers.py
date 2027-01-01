from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.api.reader import CurrentReader
from app.core.errors import add_error_handlers
from app.core.settings import load_settings
from app.main import app, lifespan
from app.services.readers import hash_secret

pytestmark = pytest.mark.usefixtures("tables")

# The only /v1 endpoints that work without a token
# A picture on a page cannot send a token
OPEN_TO_ALL = {("/v1/readers", "post"), ("/v1/covers/{number}.jpg", "get")}


@pytest.fixture
def client() -> Iterator[TestClient]:
    """The real API, and one more endpoint that needs a token."""
    test_app = FastAPI(lifespan=lifespan)
    add_error_handlers(test_app)
    test_app.router.routes.extend(app.router.routes)

    @test_app.get("/v1/whoami")
    async def whoami(reader: CurrentReader) -> UUID:
        return reader.id

    with TestClient(test_app) as test_client:
        yield test_client


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_a_new_reader_gets_an_id_and_a_token(client: TestClient) -> None:
    response = client.post("/v1/readers")

    assert response.status_code == 201
    body = response.json()
    assert body.keys() == {"reader_id", "token"}
    assert UUID(body["reader_id"])
    assert len(body["token"]) >= 43


def test_each_token_finds_its_own_reader(client: TestClient) -> None:
    first, second = (client.post("/v1/readers").json() for _ in range(2))

    assert first["token"] != second["token"]
    for reader in (first, second):
        response = client.get("/v1/whoami", headers=bearer(reader["token"]))
        assert response.status_code == 200
        assert response.json() == reader["reader_id"]


def test_the_token_itself_is_not_saved(client: TestClient) -> None:
    new = client.post("/v1/readers").json()

    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT readers::text, tokens::text, tokens.token_hash"
                " FROM readers JOIN tokens ON reader_id = id WHERE id = :id"
            ),
            {"id": new["reader_id"]},
        ).one()
    engine.dispose()

    assert new["token"] not in row[0] + row[1]
    assert len(row.token_hash) == 64


def test_several_tokens_open_the_same_journal(client: TestClient) -> None:
    """Later, each device that logs in has its own."""
    phone = client.post("/v1/readers").json()
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO tokens (token_hash, reader_id) VALUES (:token_hash, :id)"),
            {"token_hash": hash_secret("laptop " + phone["token"]), "id": phone["reader_id"]},
        )
    engine.dispose()

    for token in (phone["token"], "laptop " + phone["token"]):
        response = client.get("/v1/whoami", headers=bearer(token))
        assert response.json() == phone["reader_id"]

    client.delete("/v1/me", headers=bearer(phone["token"]))

    for token in (phone["token"], "laptop " + phone["token"]):
        assert client.get("/v1/whoami", headers=bearer(token)).status_code == 401


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": ""},
        {"Authorization": "Bearer"},
        {"Authorization": "Bearer "},
        {"Authorization": "Basic YTpi"},
        bearer("not-a-real-token"),
        bearer("a" * 5000),
    ],
)
def test_a_missing_or_wrong_token_is_refused(client: TestClient, headers: dict[str, str]) -> None:
    client.post("/v1/readers")

    response = client.get("/v1/whoami", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {
        "error": {
            "code": "unauthorized",
            "message": "We don't know who is asking.",
            "retry": False,
        }
    }


def test_the_saved_hash_does_not_work_as_a_token(client: TestClient) -> None:
    client.post("/v1/readers")
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as connection:
        token_hash = connection.scalar(text("SELECT token_hash FROM readers LIMIT 1"))
    engine.dispose()

    assert client.get("/v1/whoami", headers=bearer(str(token_hash))).status_code == 401


def test_every_other_v1_endpoint_needs_a_token() -> None:
    open_endpoints = {
        (path, method)
        for path, methods in app.openapi()["paths"].items()
        for method, details in methods.items()
        if path.startswith("/v1") and not details.get("security")
    }

    assert open_endpoints == OPEN_TO_ALL
