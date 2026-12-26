"""The live backend's own database login."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, NullPool, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ProgrammingError

from app.api_login import LOGIN, allow_api
from app.core.settings import load_settings
from app.main import app
from tests.sounds import recording

pytestmark = pytest.mark.usefixtures("tables")

PASSWORD = "it's 100% made: up"


@pytest.fixture
def owner() -> Iterator[Engine]:
    engine = create_engine(load_settings().sqlalchemy_url, poolclass=NullPool)
    yield engine
    engine.dispose()


@pytest.fixture
def backend(owner: Engine) -> Engine:
    allow_api(owner, PASSWORD)
    address = make_url(owner.url).set(username=LOGIN, password=PASSWORD)
    return create_engine(address, poolclass=NullPool)


def test_it_can_use_the_rows_of_every_table_we_have(owner: Engine, backend: Engine) -> None:
    # Asks the database itself, so tables we add later are checked too
    tables = set(inspect(owner).get_table_names()) - {"alembic_version"}
    with backend.connect() as connection:
        for table in tables:
            for right in ("SELECT", "INSERT", "UPDATE", "DELETE"):
                allowed = connection.scalar(
                    text("SELECT has_table_privilege(:table, :right)"),
                    {"table": table, "right": right},
                )
                assert allowed, f"{right} on {table}"


@pytest.mark.parametrize(
    "change",
    [
        "DROP TABLE readers",
        "ALTER TABLE readers ADD COLUMN note text",
        "TRUNCATE readers CASCADE",
        "CREATE TABLE notes (id int)",
        "DELETE FROM alembic_version",
        "CREATE ROLE stranger",
        "ALTER ROLE blurt_api SUPERUSER",
        # Superusers can run programs on the server this way
        "COPY (SELECT 1) TO PROGRAM 'cat'",
        "SELECT pg_read_file('/etc/passwd')",
    ],
)
def test_it_cannot_do_more_than_that(backend: Engine, change: str) -> None:
    with (
        backend.connect() as connection,
        pytest.raises(ProgrammingError, match=r"permission denied|must be owner"),
    ):
        connection.execute(text(change))


def test_the_whole_backend_works_with_it(backend: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    address = backend.url.set(drivername="postgresql")
    monkeypatch.setenv("DATABASE_URL", address.render_as_string(hide_password=False))

    with TestClient(app) as client:
        token = client.post("/v1/readers").json()["token"]
        client.headers["Authorization"] = f"Bearer {token}"
        changed = client.patch("/v1/me", json={"language": "hi-IN"})
        heard = client.post("/v1/transcripts", files={"audio": ("a.wav", recording(), "audio/wav")})
        client.get("/v1/me")

    assert (changed.status_code, heard.status_code) == (200, 200)
    with backend.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM sarvam_calls"))


def test_an_empty_password_is_refused(owner: Engine) -> None:
    with pytest.raises(RuntimeError, match="make server-setup"):
        allow_api(owner, "")
