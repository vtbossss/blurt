"""A second Sarvam account, for when the first one cannot pay."""

import asyncio
import logging
from collections.abc import Callable, Sequence

import httpx2
import pytest

from app.clients import sarvam
from app.clients.sarvam import BACKUP_SECONDS, Sarvam, Transcript
from app.core import usage
from app.core.errors import ApiError

HEARD = httpx2.Response(200, json={"transcript": "Hello", "language_code": "en-IN"})
NO_CREDITS = httpx2.Response(402, json={"error": {"code": "insufficient_quota_error"}})
WRONG_KEY = httpx2.Response(403, json={"error": {"code": "invalid_api_key_error"}})
BUSY = httpx2.Response(429)

type Answer = httpx2.Response | Exception


class Clock:
    now = 1000.0


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    clock = Clock()
    monkeypatch.setattr(sarvam, "monotonic", lambda: clock.now)
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    return clock


def ask(
    answers: Sequence[tuple[str, Answer]],
    *,
    times: int = 1,
    backup_key: str = "second",
    between: Callable[[], None] = lambda: None,
) -> tuple[list[Transcript | ApiError], list[usage.SarvamCall]]:
    """Each answer says which key we expect to see first."""
    left = iter(answers)

    def answer(request: httpx2.Request) -> httpx2.Response:
        key, given = next(left)
        assert request.headers["api-subscription-key"] == key
        if isinstance(given, Exception):
            raise given
        return given

    async def run() -> tuple[list[Transcript | ApiError], list[usage.SarvamCall]]:
        used = usage.start()
        client = Sarvam("first", httpx2.MockTransport(answer), backup_key=backup_key)
        got: list[Transcript | ApiError] = []
        for number in range(times):
            if number:
                between()
            try:
                got.append(await client.transcribe(b"sound", 5))
            except ApiError as error:
                got.append(error)
        await client.close()
        return got, used.calls

    result = asyncio.run(run())
    assert list(left) == []
    return result


def test_the_first_key_does_everything_while_it_can() -> None:
    _, calls = ask([("first", HEARD)] * 3, times=3)

    assert [call.backup for call in calls] == [False] * 3


@pytest.mark.parametrize("problem", [NO_CREDITS, WRONG_KEY])
def test_the_backup_takes_over_when_the_first_cannot_pay(
    problem: httpx2.Response, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING)

    [got, again], calls = ask([("first", problem), ("second", HEARD), ("second", HEARD)], times=2)

    # Nobody notices, and the next one does not ask the first key again
    assert (got, again) == (Transcript("Hello", "en-IN"),) * 2
    assert [(call.backup, call.result == "ok") for call in calls] == [
        (False, False),
        (True, True),
        (True, True),
    ]
    assert "Using the backup Sarvam key" in caplog.text
    assert "second" not in caplog.text


def test_only_the_call_that_worked_counts_as_paid() -> None:
    _, calls = ask([("first", NO_CREDITS), ("second", HEARD)])

    assert usage.Usage(calls=calls).speech_seconds_charged() == 5


def test_after_an_hour_we_try_the_first_key_again(clock: Clock) -> None:
    def an_hour_later() -> None:
        clock.now += BACKUP_SECONDS

    _, calls = ask(
        [("first", NO_CREDITS), ("second", HEARD), ("first", HEARD), ("first", HEARD)],
        times=3,
        between=an_hour_later,
    )

    assert [call.backup for call in calls] == [False, True, False, False]


def test_if_the_backup_runs_out_we_go_back_to_the_first() -> None:
    answers = [
        ("first", NO_CREDITS),
        ("second", HEARD),
        ("second", NO_CREDITS),
        ("first", HEARD),
        ("first", HEARD),
    ]

    _, calls = ask(answers, times=3)

    assert [call.backup for call in calls] == [False, True, True, False, False]


def test_if_nobody_can_pay_the_reader_hears_it_once() -> None:
    [got], calls = ask([("first", NO_CREDITS), ("second", NO_CREDITS)])

    assert isinstance(got, ApiError)
    assert (got.status_code, got.code) == (503, "sarvam_unavailable")
    assert [call.result for call in calls] == ["no_credits", "no_credits"]


@pytest.mark.parametrize(
    "problem", [BUSY, httpx2.Response(503), httpx2.ConnectError("down")], ids=str
)
def test_the_backup_is_never_there_to_send_more(problem: Answer) -> None:
    """Sarvam's limits are for each account. Two accounts must not get us around them."""
    [got], calls = ask([("first", problem), ("first", problem)])

    assert isinstance(got, ApiError)
    assert [call.backup for call in calls] == [False, False]


@pytest.mark.parametrize("problem", [httpx2.Response(500), httpx2.ReadTimeout("slow")], ids=str)
def test_a_call_that_may_have_cost_something_is_not_sent_again(problem: Answer) -> None:
    [got], _ = ask([("first", problem)])

    assert isinstance(got, ApiError)


def test_a_busy_backup_gets_its_second_try_too() -> None:
    [got], calls = ask([("first", NO_CREDITS), ("second", BUSY), ("second", HEARD)])

    assert got == Transcript("Hello", "en-IN")
    assert [call.result for call in calls] == ["no_credits", "busy", "ok"]


def test_without_a_backup_nothing_changes() -> None:
    [got], calls = ask([("first", NO_CREDITS)], backup_key="")

    assert isinstance(got, ApiError)
    assert len(calls) == 1
