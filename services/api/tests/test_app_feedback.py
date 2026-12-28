"""What people think of Blurt."""

import asyncio
from collections.abc import Iterator
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text
from sqlalchemy.exc import OperationalError

from app.core.settings import load_settings
from app.main import app
from app.repositories import feedback
from app.repositories.database import create_engine as async_engine
from app.repositories.database import create_sessions
from app.services import app_feedback, usage
from app.services.limits import today


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def saved() -> list[tuple[str | None, str | None]]:
    return [(row.feeling, row.words) for row in run("SELECT feeling, words FROM feedback")]


@pytest.fixture(autouse=True)
def nothing_before(tables: None) -> Iterator[None]:
    run("DELETE FROM feedback")
    yield
    run("DELETE FROM feedback")


@pytest.fixture
def client() -> Iterator[TestClient]:
    # Shows our own answer to a crash, as readers get it
    with TestClient(app, raise_server_exceptions=False) as test_client:
        start_again(test_client)
        yield test_client


def start_again(client: TestClient) -> None:
    """As a new reader."""
    client.headers.pop("Authorization", None)
    token = client.post("/v1/readers").json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"


@pytest.mark.parametrize(
    ("answer", "kept"),
    [
        ({"feeling": "love_it"}, ("love_it", None)),
        ({"words": "  Add a\r\ndark theme. "}, (None, "Add a\ndark theme.")),
        ({"feeling": "okay", "words": "अच्छा है 🙂"}, ("okay", "अच्छा है 🙂")),
        ({"feeling": "not_for_me", "words": None}, ("not_for_me", None)),
        ({"words": "a" * 1000 + " "}, (None, "a" * 1000)),
    ],
)
def test_a_tap_some_words_or_both(
    client: TestClient, answer: dict[str, str | None], kept: tuple[str | None, str | None]
) -> None:
    response = client.post("/v1/feedback", json=answer)

    assert (response.status_code, response.content) == (204, b"")
    assert saved() == [kept]


@pytest.mark.parametrize(
    "answer",
    [{}, {"feeling": None}, {"feeling": "great"}, {"words": " \n "}, {"words": "a" * 1001}],
)
def test_an_empty_or_wrong_answer_is_refused(client: TestClient, answer: dict[str, str]) -> None:
    response = client.post("/v1/feedback", json=answer)

    assert (response.status_code, response.json()["error"]["code"]) == (422, "invalid_input")
    assert saved() == []


def test_it_needs_a_token(client: TestClient) -> None:
    client.headers.pop("Authorization")

    assert client.post("/v1/feedback", json={"feeling": "okay"}).status_code == 401


def test_nothing_says_who_it_was(client: TestClient) -> None:
    run("DELETE FROM requests")
    client.post("/v1/feedback", json={"feeling": "okay", "words": "Hello"})

    [row] = run("SELECT * FROM feedback")
    assert row._asdict() == {"id": row.id, "day": today(), "feeling": "okay", "words": "Hello"}
    [request] = run("SELECT reader_id, status FROM requests WHERE endpoint = 'POST /v1/feedback'")
    assert tuple(request) == (None, 204)


def test_a_few_a_day_from_each_reader(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = [client.post("/v1/feedback", json={"feeling": "okay"}) for _ in range(6)]

    assert [answer.status_code for answer in answers] == [204] * 5 + [429]
    assert answers[-1].json()["error"]["code"] == "daily_limit"
    assert len(saved()) == 5
    start_again(client)
    assert client.post("/v1/feedback", json={"feeling": "okay"}).status_code == 204

    monkeypatch.setattr(app_feedback, "today", lambda: today() + timedelta(days=1))
    codes = [client.post("/v1/feedback", json={"feeling": "okay"}).status_code for _ in range(5)]
    assert codes == [204] * 5


def test_one_that_was_not_saved_does_not_count(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: object) -> None:
        raise OperationalError("", {}, Exception())

    with monkeypatch.context() as patch:
        patch.setattr(feedback, "add", broken)
        codes = [
            client.post("/v1/feedback", json={"feeling": "okay"}).status_code for _ in "123456"
        ]
    assert codes == [500] * 6

    assert client.post("/v1/feedback", json={"feeling": "okay"}).status_code == 204


def test_old_answers_are_deleted_after_90_days() -> None:
    def add(day: date) -> None:
        run(
            "INSERT INTO feedback (id, day, words) VALUES (gen_random_uuid(), :day, :words)",
            day=day,
            words=str(day),
        )

    async def clean() -> None:
        engine = async_engine(load_settings().sqlalchemy_url)
        await usage.delete_old(create_sessions(engine))
        await engine.dispose()

    kept = today() - timedelta(days=90)
    add(kept)
    add(kept - timedelta(days=1))

    asyncio.run(clean())

    assert saved() == [(None, str(kept))]
