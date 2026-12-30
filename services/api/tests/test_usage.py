import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text
from sqlalchemy.exc import OperationalError

from app.clients import sarvam
from app.clients.sarvam import Sarvam
from app.core.settings import load_settings
from app.core.usage import start
from app.main import app
from app.repositories import database
from app.services import usage
from app.services.audio import to_wav
from tests.sounds import hum, recording, silence
from tests.speaking import create_sarvam, speak

pytestmark = pytest.mark.usefixtures("tables")

WORDS = "मेरी private बात"
HEARD = {"transcript": WORDS, "language_code": "hi-IN"}


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def requests() -> list[Row[Any]]:
    """Without the ones that only add a book to speak about."""
    return run("SELECT * FROM requests WHERE endpoint != 'POST /v1/books' ORDER BY created_at")


def sarvam_calls() -> list[Row[Any]]:
    """Only speech. The takeaways are in test_entries.py."""
    return run("SELECT * FROM sarvam_calls WHERE job = 'speech' ORDER BY amount_in, result")


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """A guest who already has a token, and no rows yet."""
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    with TestClient(app) as test_client:
        new = test_client.post("/v1/readers").json()
        test_client.headers["Authorization"] = f"Bearer {new['token']}"
        test_client.headers["X-Test-Reader"] = new["reader_id"]
        run("DELETE FROM requests")
        run("DELETE FROM sarvam_calls")
        yield test_client


def send(client: TestClient, audio: bytes | None = None) -> httpx2.Response:
    return speak(client, recording(2) if audio is None else audio)


def answer(*answers: httpx2.Response | Exception) -> None:
    left = iter(answers)

    def handler(_: httpx2.Request) -> httpx2.Response:
        found = next(left)
        if isinstance(found, Exception):
            raise found
        return found

    app.state.sarvam = create_sarvam(handler)


def test_a_recording_leaves_one_request_and_one_call(client: TestClient) -> None:
    answer(httpx2.Response(200, json=HEARD))

    send(client)

    [request], [call] = requests(), sarvam_calls()
    assert request.endpoint == "POST /v1/books/{book_id}/entries"
    assert (request.status, request.error_code) == (201, None)
    assert (call.job, call.model, call.fake) == ("speech", "saaras:v4", False)
    assert (call.amount_in, call.unit, call.amount_out) == (2, "seconds", None)
    assert (call.language, call.result) == ("hi-IN", "ok")
    assert str(request.reader_id) == str(call.reader_id) == client.headers["X-Test-Reader"]
    assert request.milliseconds >= call.milliseconds >= 0


def test_what_was_said_and_the_token_are_never_saved(client: TestClient) -> None:
    answer(httpx2.Response(200, json=HEARD))

    assert send(client).json()["transcript"] == WORDS

    saved = str(requests()) + str(sarvam_calls())
    token = client.headers["Authorization"].removeprefix("Bearer ")
    for private in (WORDS, "private", token, "diary"):
        assert private not in saved


def test_every_part_of_a_long_recording_is_counted(client: TestClient) -> None:
    answer(*(httpx2.Response(200, json=HEARD) for _ in range(2)))

    send(client, to_wav(hum(20) + silence(0.6) + hum(20)))

    assert len(requests()) == 1
    calls = sarvam_calls()
    assert len(calls) == 2
    assert sum(call.amount_in for call in calls) == pytest.approx(40.6)


def test_a_second_try_is_its_own_call(client: TestClient) -> None:
    answer(httpx2.Response(503), httpx2.Response(200, json=HEARD))

    assert send(client).status_code == 201

    assert sorted(call.result for call in sarvam_calls()) == ["busy", "ok"]


@pytest.mark.parametrize(
    ("problem", "result", "code"),
    [
        (httpx2.Response(400), "refused", "audio_unreadable"),
        (httpx2.Response(402), "no_credits", "sarvam_unavailable"),
        (httpx2.Response(403), "wrong_key", "sarvam_unavailable"),
        (httpx2.Response(500), "failed", "sarvam_unavailable"),
        (httpx2.ReadTimeout("slow"), "no_answer", "sarvam_unavailable"),
    ],
    ids=["refused", "no credits", "wrong key", "failed", "slow"],
)
def test_it_says_what_went_wrong(
    client: TestClient, problem: httpx2.Response | Exception, result: str, code: str
) -> None:
    answer(problem)

    send(client)

    assert [call.result for call in sarvam_calls()] == [result]
    assert [request.error_code for request in requests()] == [code]


def test_not_reaching_sarvam_is_counted_twice(client: TestClient) -> None:
    answer(httpx2.ConnectError("down"), httpx2.ConnectError("down"))

    send(client)

    assert [call.result for call in sarvam_calls()] == ["unreachable", "unreachable"]


def test_a_call_we_stopped_waiting_for_still_counts() -> None:
    """Sarvam may charge for it, because it already had the recording."""
    used = start()

    async def handler(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(30)
        raise AssertionError("Nobody waits this long")

    async def stop_early() -> None:
        sarvam = Sarvam("fake", transport=httpx2.MockTransport(handler))
        with pytest.raises(TimeoutError):
            async with asyncio.timeout(0.05):
                await sarvam.transcribe(recording(), 1)
        await sarvam.close()

    asyncio.run(stop_early())

    assert [call.result for call in used.calls] == ["stopped"]
    assert used.speech_seconds_charged() == 1


def test_a_refused_recording_uses_nothing(client: TestClient) -> None:
    send(client, b"not audio")

    [request] = requests()
    assert (request.status, request.error_code) == (422, "audio_unreadable")
    assert sarvam_calls() == []


def test_the_fake_is_marked(client: TestClient) -> None:
    send(client)

    assert [call.fake for call in sarvam_calls()] == [True]


def test_a_new_guest_and_a_stranger_are_told_apart(client: TestClient) -> None:
    new = client.post("/v1/readers").json()["reader_id"]
    client.headers["Authorization"] = "Bearer wrong"
    send(client)

    guest, stranger = requests()
    assert (guest.endpoint, str(guest.reader_id)) == ("POST /v1/readers", new)
    assert (stranger.status, stranger.error_code, stranger.reader_id) == (401, "unauthorized", None)


def test_a_crash_is_saved_too(client: TestClient) -> None:
    answer(httpx2.Response(200, json={"a new shape": 1}))

    send(client)

    [request] = requests()
    assert (request.status, request.error_code) == (500, "server_error")


def test_health_checks_and_unknown_addresses_leave_no_rows(client: TestClient) -> None:
    client.get("/health")
    client.get("/v1/my-secret-diary")
    client.get("/wp-admin")

    assert requests() == []


def test_our_own_tests_are_not_people(client: TestClient) -> None:
    """The dashboard once said that 21 people had an error, and all of it was `make api-try`."""
    client.headers["User-Agent"] = "blurt-test"
    answer(httpx2.Response(200, json=HEARD))

    client.post("/v1/readers")
    client.get("/v1/books/search", params={"q": ""})
    assert send(client).status_code == 201

    assert run("SELECT * FROM requests") == []
    # Sarvam still charged for it
    [call] = sarvam_calls()
    assert (call.result, call.reader_id) == ("ok", None)


def test_a_crash_in_our_own_tests_is_still_saved(client: TestClient) -> None:
    client.headers["User-Agent"] = "blurt-test"
    answer(httpx2.Response(200, json={"a new shape": 1}))

    send(client)

    [request] = requests()
    assert (request.status, request.reader_id) == (500, None)


def test_the_reader_still_gets_an_answer_if_saving_fails(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def broken(*_: object) -> None:
        raise OperationalError("INSERT", {}, Exception("down"))

    monkeypatch.setattr("app.repositories.usage.add", broken)

    assert send(client).status_code == 201
    assert "Could not save what a request used" in caplog.text


def test_deleting_a_reader_keeps_the_numbers_but_not_who(client: TestClient) -> None:
    send(client)

    run("DELETE FROM readers WHERE id = :id", id=client.headers["X-Test-Reader"])

    assert [row.reader_id for row in requests() + sarvam_calls()] == [None, None]


def test_rows_go_after_30_days(client: TestClient) -> None:
    for days in (29, 31):
        send(client)
        for table in ("requests", "sarvam_calls"):
            # Move only the new row into the past
            run(
                f"UPDATE {table} SET created_at = now() - make_interval(days => :days)"
                " WHERE created_at > now() - interval '1 day'",
                days=days,
            )

    async def tidy() -> None:
        engine = database.create_engine(load_settings().sqlalchemy_url)
        await usage.delete_old(database.create_sessions(engine))
        await engine.dispose()

    asyncio.run(tidy())

    for [row] in (requests(), sarvam_calls()):
        assert (datetime.now(UTC) - row.created_at).days == 29


def test_old_rows_are_deleted_when_the_backend_starts() -> None:
    with TestClient(app) as client:
        client.post("/v1/readers")
    run("UPDATE requests SET created_at = now() - interval '31 days'")

    with TestClient(app):
        assert requests() == []
