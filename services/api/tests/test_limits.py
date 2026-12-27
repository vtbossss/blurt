"""Daily limits. If these break, strangers could use up our Sarvam credits."""

import asyncio
import hashlib
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text
from sqlalchemy.exc import OperationalError

from app.clients import sarvam
from app.core.errors import ApiError
from app.core.settings import load_settings
from app.main import app
from app.repositories import daily_use, database
from app.repositories.tables import SpeechUse
from app.services import limits, usage
from app.services.audio import to_wav
from app.services.limits import EVERYONE, NewGuests, RecapLimits, SpeechLimits
from tests import speaking
from tests.sounds import hum, recording, silence
from tests.speaking import create_sarvam

pytestmark = pytest.mark.usefixtures("tables")

HEARD = {"transcript": "एक बात", "language_code": "hi-IN"}


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def counts() -> dict[str, float]:
    """Without the internet addresses, which have their own tests."""
    query = "SELECT * FROM speech_use WHERE who NOT LIKE 'address %'"
    return {row.who: row.seconds for row in run(query)}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Each reader may speak for 10 seconds a day, and everyone together for 15."""
    monkeypatch.setenv("DAILY_SPEECH_SECONDS_PER_READER", "10")
    monkeypatch.setenv("DAILY_SPEECH_SECONDS", "15")
    monkeypatch.setenv("MIN_COUNTED_SPEECH_SECONDS", "0")
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    run("DELETE FROM speech_use")
    with TestClient(app) as test_client:
        yield test_client
    run("DELETE FROM speech_use")


def new_reader(client: TestClient) -> dict[str, str]:
    body = client.post("/v1/readers").json()
    return {"Authorization": f"Bearer {body['token']}", "X-Test-Reader": body["reader_id"]}


def answer(*answers: httpx2.Response | Exception) -> list[httpx2.Request]:
    """Swap in a Sarvam that costs credits. Returns what it was sent."""
    sent: list[httpx2.Request] = []
    left = iter(answers)

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        found = next(left, None) or httpx2.Response(200, json=HEARD)
        if isinstance(found, Exception):
            raise found
        return found

    app.state.sarvam = create_sarvam(handler)
    return sent


def speak(client: TestClient, reader: dict[str, str], seconds: float) -> httpx2.Response:
    return speaking.speak(client, recording(seconds), reader)


def test_a_reader_can_use_all_their_time_but_no_more(client: TestClient) -> None:
    sent = answer()
    reader = new_reader(client)

    assert speak(client, reader, 6).status_code == 201
    assert speak(client, reader, 4).status_code == 201
    response = speak(client, reader, 1)

    assert response.status_code == 429
    assert response.json() == {
        "error": {
            "code": "daily_limit",
            "message": "That goes over your limit for today. You can talk again tomorrow.",
            "retry": False,
        }
    }
    assert len(sent) == 2


def test_a_shorter_recording_still_fits_after_a_refused_one(client: TestClient) -> None:
    answer()
    reader = new_reader(client)
    speak(client, reader, 6)

    assert speak(client, reader, 5).status_code == 429
    assert speak(client, reader, 4).status_code == 201


def test_one_reader_does_not_use_up_another(client: TestClient) -> None:
    answer()
    speak(client, new_reader(client), 10)

    assert speak(client, new_reader(client), 5).status_code == 201


def test_new_guests_cannot_get_past_the_limit_for_everyone(client: TestClient) -> None:
    sent = answer()
    speak(client, new_reader(client), 10)
    speak(client, new_reader(client), 5)
    last = new_reader(client)

    response = speak(client, last, 1)

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "daily_limit"
    assert response.json()["error"]["message"].startswith("Blurt has reached its limit")
    assert len(sent) == 2
    # It was refused, so it does not count for that reader either
    assert last["X-Test-Reader"] not in counts()
    assert counts()[EVERYONE] == 15


def test_the_first_recording_of_the_day_can_be_too_much(client: TestClient) -> None:
    sent = answer()

    assert speak(client, new_reader(client), 11).status_code == 429
    assert sent == []
    assert counts() == {}


def test_zero_turns_speech_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DAILY_SPEECH_SECONDS", "0")
    with TestClient(app) as client:
        sent = answer()

        assert speak(client, new_reader(client), 1).status_code == 429
    assert sent == []


def test_recordings_at_the_same_moment_cannot_share_the_last_seconds(client: TestClient) -> None:
    async def all_at_once() -> list[str | None]:
        engine = database.create_engine(load_settings().sqlalchemy_url)
        sessions = database.create_sessions(engine)
        results = await asyncio.gather(
            *(
                daily_use.add(
                    sessions, SpeechUse, limits.today(), 10, {f"reader {n}": 100, EVERYONE: 50}
                )
                for n in range(12)
            )
        )
        await engine.dispose()
        return results

    results = asyncio.run(all_at_once())

    assert results.count(None) == 5
    assert results.count(EVERYONE) == 7
    assert counts()[EVERYONE] == 50
    assert len(counts()) == 6


@pytest.mark.parametrize(
    "problem",
    [
        httpx2.Response(503),
        httpx2.Response(402),
        httpx2.Response(403),
        httpx2.Response(400),
        httpx2.ConnectError("down"),
    ],
    ids=["busy", "no credits", "wrong key", "refused", "unreachable"],
)
def test_time_comes_back_if_sarvam_did_no_work(
    client: TestClient, problem: httpx2.Response | Exception
) -> None:
    answer(problem, problem)
    reader = new_reader(client)

    assert speak(client, reader, 10).status_code != 201

    assert counts() == {reader["X-Test-Reader"]: 0, EVERYONE: 0}
    answer()
    assert speak(client, reader, 10).status_code == 201


@pytest.mark.parametrize(
    "problem", [httpx2.Response(500), httpx2.ReadTimeout("slow")], ids=["failed", "slow"]
)
def test_time_is_gone_if_sarvam_may_charge(
    client: TestClient, problem: httpx2.Response | Exception
) -> None:
    answer(problem)
    reader = new_reader(client)

    assert speak(client, reader, 6).status_code == 503

    assert counts() == {reader["X-Test-Reader"]: 6, EVERYONE: 6}


def test_a_second_try_counts_once(client: TestClient) -> None:
    sent = answer(httpx2.Response(503))
    reader = new_reader(client)

    assert speak(client, reader, 6).status_code == 201

    assert len(sent) == 2
    assert counts()[EVERYONE] == 6


def test_a_short_recording_counts_as_10_seconds(client: TestClient) -> None:
    """Even one word makes us write takeaways, so thousands of them would cost a lot."""
    app.state.speech_limits = SpeechLimits(
        each_reader=25, each_address=100, everyone=100, at_least=10
    )
    answer(httpx2.Response(200, json=HEARD), httpx2.Response(400))
    reader = new_reader(client)

    assert speak(client, reader, 1).status_code == 201
    assert counts()[EVERYONE] == 10
    # Sarvam refused this one, so all of it comes back
    assert speak(client, reader, 1).status_code == 422
    assert counts()[EVERYONE] == 10
    assert speak(client, reader, 12).status_code == 201
    assert counts()[EVERYONE] == 22
    assert speak(client, reader, 1).status_code == 429


def test_every_part_of_a_long_recording_counts(monkeypatch: pytest.MonkeyPatch) -> None:
    run("DELETE FROM speech_use")
    with TestClient(app) as client:
        answer()
        speaking.speak(client, to_wav(hum(20) + silence(0.6) + hum(20)), new_reader(client))

    assert counts()[EVERYONE] == pytest.approx(40.6)


def test_nothing_is_sent_if_we_cannot_count_it(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: object) -> None:
        raise OperationalError("INSERT", {}, Exception("down"))

    sent = answer()
    reader = new_reader(client)
    monkeypatch.setattr("app.repositories.daily_use.add", broken)

    assert speak(client, reader, 1).json()["error"]["code"] == "server_error"
    assert sent == []


def test_the_reader_still_gets_an_answer_if_giving_back_fails(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def broken(*_: object) -> None:
        raise OperationalError("UPDATE", {}, Exception("down"))

    answer(httpx2.Response(400))
    reader = new_reader(client)
    monkeypatch.setattr("app.repositories.daily_use.take_off", broken)

    assert speak(client, reader, 1).json()["error"]["code"] == "audio_unreadable"
    assert "Could not give back unused speech" in caplog.text


def test_the_free_fake_is_not_counted(client: TestClient) -> None:
    reader = new_reader(client)

    for _ in range(3):
        assert speak(client, reader, 10).status_code == 201

    assert counts() == {}


def test_a_new_day_starts_at_midnight_in_india(monkeypatch: pytest.MonkeyPatch) -> None:
    class Clock(datetime):
        now_utc: datetime

        @classmethod
        def now(cls, tz: object = None) -> datetime:  # type: ignore[override]
            return cls.now_utc

    monkeypatch.setattr(limits, "datetime", Clock)

    Clock.now_utc = datetime(2026, 12, 29, 18, 29, tzinfo=UTC)
    assert limits.today() == date(2026, 12, 29)
    Clock.now_utc = datetime(2026, 12, 29, 18, 30, tzinfo=UTC)
    assert limits.today() == date(2026, 12, 30)


def test_yesterday_does_not_count_and_is_deleted(client: TestClient) -> None:
    answer()
    reader = new_reader(client)
    speak(client, reader, 10)
    run("UPDATE speech_use SET day = day - 1")

    assert speak(client, reader, 10).status_code == 201

    async def tidy() -> None:
        engine = database.create_engine(load_settings().sqlalchemy_url)
        await usage.delete_old(database.create_sessions(engine))
        await engine.dispose()

    asyncio.run(tidy())
    assert {row.day for row in run("SELECT day FROM speech_use")} == {limits.today()}


def test_one_address_can_only_start_so_many_guests(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DAILY_GUESTS_PER_ADDRESS", "2")
    with TestClient(app, client=("203.0.113.1", 1)) as client:
        statuses = [client.post("/v1/readers").status_code for _ in range(3)]
        response = client.post("/v1/readers")
        # Only that address is full
        app.state.new_guests.add("203.0.113.2")

    assert statuses == [201, 201, 429]
    assert response.json()["error"]["code"] == "daily_limit"


def test_new_guests_are_welcome_again_the_next_day(monkeypatch: pytest.MonkeyPatch) -> None:
    guests = NewGuests(1)
    guests.add("203.0.113.1")
    with pytest.raises(ApiError):
        guests.add("203.0.113.1")

    tomorrow = limits.today() + timedelta(days=1)
    monkeypatch.setattr(limits, "today", lambda: tomorrow)

    guests.add("203.0.113.1")


def test_one_ipv6_block_is_one_address() -> None:
    guests = NewGuests(1)
    guests.add("2001:db8:0:1::1")
    guests.add("2001:db8:0:2::1")
    with pytest.raises(ApiError):
        guests.add("2001:db8:0:1:ffff::2")


def from_address(address: str) -> TestClient:
    """The same running backend, called from somewhere else. Only use it inside another client."""
    return TestClient(app, client=(address, 1))


def test_one_address_cannot_use_up_the_day_for_everyone(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DAILY_SPEECH_SECONDS_PER_READER", "10")
    monkeypatch.setenv("DAILY_SPEECH_SECONDS_PER_ADDRESS", "15")
    monkeypatch.setenv("DAILY_SPEECH_SECONDS", "100")
    monkeypatch.setenv("MIN_COUNTED_SPEECH_SECONDS", "0")
    run("DELETE FROM speech_use")
    with from_address("203.0.113.1") as client:
        sent = answer(httpx2.Response(400))
        # Sarvam refused this one, so it comes back
        assert speak(client, new_reader(client), 10).status_code == 422
        assert speak(client, new_reader(client), 10).status_code == 201
        last = new_reader(client)
        response = speak(client, last, 10)
        # What is left can still be used
        assert speak(client, last, 5).status_code == 201

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "daily_limit"
    assert "Your internet connection" in response.json()["error"]["message"]
    assert len(sent) == 3
    assert counts()[EVERYONE] == 15

    # Everyone else goes on
    with from_address("203.0.113.2") as client:
        answer()
        assert speak(client, new_reader(client), 10).status_code == 201
    run("DELETE FROM speech_use")


def test_the_address_itself_is_never_saved() -> None:
    run("DELETE FROM speech_use")
    with from_address("203.0.113.1") as client:
        answer()
        speak(client, new_reader(client), 1)

    [row] = run("SELECT who FROM speech_use WHERE who LIKE 'address %'")
    assert "203.0.113" not in row.who
    # Anyone could try every address, unless a secret is mixed in
    assert hashlib.sha256(b"203.0.113.1").hexdigest() not in row.who
    run("DELETE FROM speech_use")


def test_one_ipv6_block_has_one_count() -> None:
    reader, some_limits = uuid4(), RecapLimits(each_reader=1, each_address=1, everyone=1)

    first, second, other = (
        limits._counts(some_limits, reader, address).keys()
        for address in ("2001:db8:0:1::1", "2001:db8:0:1:ffff::2", "2001:db8:0:2::1")
    )

    assert first == second
    assert first != other
