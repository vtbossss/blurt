"""One internet address cannot make Blurt slow for everyone."""

import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.api import speed
from app.api.speed import Speed
from app.core.settings import load_settings
from app.main import app

pytestmark = pytest.mark.usefixtures("tables")

ENTRIES = "/v1/books/00000000-0000-0000-0000-000000000000/entries"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """An address may ask 3 times a minute, and send 2 recordings."""
    monkeypatch.setenv("REQUESTS_PER_MINUTE_PER_ADDRESS", "3")
    monkeypatch.setenv("RECORDINGS_PER_MINUTE_PER_ADDRESS", "2")
    monkeypatch.setenv("WEB_ORIGINS", "http://localhost:8081")
    # The minute must not end in the middle of a test
    monkeypatch.setattr(speed, "monotonic", lambda: 1000.0)
    with TestClient(app, client=("203.0.113.1", 1)) as test_client:
        yield test_client


def saved_requests() -> int:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as connection:
        count = connection.execute(text("SELECT count(*) FROM requests")).scalar_one()
    engine.dispose()
    return int(count)


def test_too_many_requests_are_refused_and_the_app_can_try_again(client: TestClient) -> None:
    statuses = [client.get("/v1/me").status_code for _ in range(3)]
    response = client.get("/v1/me")

    assert statuses == [401, 401, 401]
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "60"
    # The app keeps a recording and offers to send it again after this code
    assert response.json()["error"]["code"] == "server_error"
    assert response.json()["error"]["retry"] is True


def test_other_addresses_can_go_on(client: TestClient) -> None:
    for _ in range(9):
        client.get("/v1/me")

    assert TestClient(app, client=("203.0.113.2", 1)).get("/v1/me").status_code == 401


def test_one_ipv6_block_is_one_address(client: TestClient) -> None:
    for number in range(3):
        TestClient(app, client=(f"2001:db8:0:1::{number}", 1)).get("/v1/me")

    assert TestClient(app, client=("2001:db8:0:1::9", 1)).get("/v1/me").status_code == 429
    assert TestClient(app, client=("2001:db8:0:2::9", 1)).get("/v1/me").status_code == 401


def test_recordings_have_a_lower_limit_even_without_a_token(client: TestClient) -> None:
    statuses = [client.post(ENTRIES, files={"audio": b"x"}).status_code for _ in range(3)]

    assert statuses == [401, 401, 429]


def test_a_flood_leaves_no_rows_and_one_warning_without_the_address(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    for _ in range(3):
        client.get("/v1/me")
    before = saved_requests()

    with caplog.at_level(logging.WARNING):
        for _ in range(5):
            client.get("/v1/me")

    assert saved_requests() == before
    warnings = [record.getMessage() for record in caplog.records if record.name == speed.__name__]
    assert len(warnings) == 1
    assert "203.0.113" not in caplog.text


def test_the_next_minute_starts_again(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 1000.0
    monkeypatch.setattr(speed, "monotonic", lambda: now)
    limits = Speed(requests=1, recordings=1, recordings_at_once=1)
    assert limits.wait("a", recording=False) == 0
    now += 20.5
    assert limits.wait("a", recording=False) == 40
    now += 39.5
    assert limits.wait("a", recording=False) == 0


def test_only_so_many_recordings_at_once(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(speed, "monotonic", lambda: 1000.0)
    limits = Speed(requests=99, recordings=99, recordings_at_once=2)
    limits.start("a")
    limits.start("a")
    assert limits.wait("a", recording=True) == 1
    # Everything else still works while they are being sent
    assert limits.wait("a", recording=False) == 0
    assert limits.wait("b", recording=True) == 0
    limits.finish("a")
    assert limits.wait("a", recording=True) == 0


def test_a_recording_that_fails_makes_room_again(client: TestClient) -> None:
    client.post(ENTRIES, files={"audio": b"x"})

    assert not app.state.speed._working
