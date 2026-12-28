import asyncio
import logging
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.api.recording import MAX_BYTES
from app.clients import sarvam
from app.main import app
from app.services.audio import RATE, to_wav
from tests.sounds import hum, recording, silence
from tests.speaking import create_sarvam, speak

pytestmark = pytest.mark.usefixtures("tables")

SPEECH = {"request_id": "1", "transcript": "मुझे ending पसंद आई", "language_code": "hi-IN"}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """A guest who already has a token."""
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    with TestClient(app) as test_client:
        token = test_client.post("/v1/readers").json()["token"]
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client


def answer_with(*answers: httpx2.Response | Exception, key: str = "fake") -> list[httpx2.Request]:
    """Swap in a fake Sarvam that gives these answers in order. Returns what it was sent."""
    sent: list[httpx2.Request] = []
    left = iter(answers)

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        answer = next(left)
        if isinstance(answer, Exception):
            raise answer
        return answer

    app.state.sarvam = create_sarvam(handler, key)
    return sent


def refusal(status: int, code: str, message: str = "") -> httpx2.Response:
    return httpx2.Response(status, json={"error": {"code": code, "message": message}})


def answer_by_length(answers: dict[int, httpx2.Response]) -> list[int]:
    """Swap in a fake Sarvam that knows each part by its length in seconds.

    It answers only when every part has arrived, and gives the first part's answer last.
    """
    arrived: list[int] = []
    everyone = asyncio.Barrier(len(answers))

    async def handler(request: httpx2.Request) -> httpx2.Response:
        seconds = round(len(request.content) / (2 * RATE))
        arrived.append(seconds)
        await asyncio.wait_for(everyone.wait(), timeout=5)
        await asyncio.sleep(0.05 * (len(answers) - list(answers).index(seconds)))
        return answers[seconds]

    app.state.sarvam = create_sarvam(handler)
    return arrived


def heard(text: str, language: str | None) -> httpx2.Response:
    return httpx2.Response(200, json={"transcript": text, "language_code": language})


def send(client: TestClient, audio: bytes | None = None) -> httpx2.Response:
    return speak(client, recording() if audio is None else audio)


def said(response: httpx2.Response) -> tuple[str, str | None]:
    assert response.status_code == 201
    entry = response.json()
    return entry["transcript"], entry["language"]


def test_speech_becomes_text(client: TestClient) -> None:
    sent = answer_with(httpx2.Response(200, json=SPEECH))

    response = send(client)

    assert said(response) == ("मुझे ending पसंद आई", "hi-IN")
    assert str(sent[0].url) == "https://api.sarvam.ai/speech-to-text"
    assert sent[0].headers["api-subscription-key"] == "fake"
    assert b"saaras:v4" in sent[0].content
    assert b"Content-Type: audio/wav" in sent[0].content
    assert recording() in sent[0].content


@pytest.mark.parametrize("header", [None, "Bearer not-a-real-token"], ids=["missing", "wrong"])
def test_without_a_good_token_sarvam_is_never_called(
    client: TestClient, header: str | None
) -> None:
    sent = answer_with()
    del client.headers["Authorization"]
    if header:
        client.headers["Authorization"] = header

    response = send(client)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert sent == []


def test_the_file_name_is_not_passed_on(client: TestClient) -> None:
    sent = answer_with(httpx2.Response(200, json=SPEECH))

    send(client)

    assert b"My diary" not in sent[0].content


@pytest.mark.parametrize(
    "answer",
    [
        {"transcript": " ", "language_code": None},
        # What it really sends, although the docs say otherwise
        {"request_id": "1", "transcript": ""},
    ],
)
def test_silence_is_no_speech(client: TestClient, answer: dict[str, Any]) -> None:
    answer_with(httpx2.Response(200, json=answer))

    response = send(client)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "no_speech"


def test_a_recording_sarvam_refuses_is_unreadable(client: TestClient) -> None:
    answer_with(refusal(400, "invalid_request_error"))

    response = send(client)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "audio_unreadable"


@pytest.mark.parametrize(
    ("audio", "status", "code"),
    [
        (b"", 422, "audio_unreadable"),
        (b"not audio", 422, "audio_unreadable"),
        (b"x" * (MAX_BYTES + 1), 413, "audio_too_long"),
        (recording(182), 413, "audio_too_long"),
    ],
    ids=["empty", "not audio", "very large", "over 3 minutes"],
)
def test_bad_files_never_reach_sarvam(
    client: TestClient, audio: bytes, status: int, code: str
) -> None:
    sent = answer_with()

    response = send(client, audio)

    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert sent == []


def test_the_limit_is_a_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MAX_RECORDING_SECONDS", "60")
    with TestClient(app) as client:
        token = client.post("/v1/readers").json()["token"]
        client.headers["Authorization"] = f"Bearer {token}"
        sent = answer_with()

        response = send(client, recording(62))

    assert response.json()["error"]["code"] == "audio_too_long"
    assert response.json()["error"]["message"] == "Keep recordings under 1 minute."
    assert sent == []


LONG = to_wav(hum(20) + silence(0.6) + hum(15) + silence(0.6) + hum(26))


def test_a_long_recording_is_sent_together_and_joined_in_order(client: TestClient) -> None:
    arrived = answer_by_length(
        {
            20: heard("First,", "hi-IN"),
            16: heard("then", "hi-IN"),
            26: heard("the end.", "hi-IN"),
        }
    )

    response = send(client, LONG)

    assert said(response) == ("First, then the end.", "hi-IN")
    assert len(arrived) == 3


def test_the_language_is_the_one_spoken_for_longest(client: TestClient) -> None:
    answer_by_length(
        {20: heard("one", "ta-IN"), 16: heard("two", "ta-IN"), 26: heard("three", "en-IN")}
    )

    assert send(client, LONG).json()["language"] == "ta-IN"


def test_a_silent_part_is_left_out(client: TestClient) -> None:
    silent = httpx2.Response(200, json={"request_id": "1", "transcript": ""})
    answer_by_length({20: heard("one", "bn-IN"), 16: silent, 26: heard("two", "bn-IN")})

    assert said(send(client, LONG)) == ("one two", "bn-IN")


def test_one_failed_part_fails_the_whole_recording(client: TestClient) -> None:
    """Half of what someone said, with a hole in it, is worse than asking them to try again."""
    answer_by_length({20: heard("one", "hi-IN"), 16: refusal(500, "x"), 26: heard("two", "hi-IN")})

    response = send(client, LONG)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "sarvam_unavailable"
    assert "one" not in response.text


@pytest.mark.parametrize(
    "first",
    [
        refusal(503, "model_overloaded"),
        refusal(429, "rate_limit_exceeded_error"),
        httpx2.ConnectError("down"),
        httpx2.ConnectTimeout("down"),
    ],
    ids=["busy", "too many requests", "not reached", "not reached in time"],
)
def test_it_tries_once_more_if_sarvam_did_no_work(
    client: TestClient, first: httpx2.Response | Exception
) -> None:
    sent = answer_with(first, httpx2.Response(200, json=SPEECH))

    assert send(client).status_code == 201
    assert len(sent) == 2


def test_it_gives_up_after_the_second_try(client: TestClient) -> None:
    sent = answer_with(httpx2.ConnectError("down"), httpx2.ConnectError("down"))

    response = send(client)

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "sarvam_unavailable"
    assert response.json()["error"]["retry"] is True
    assert len(sent) == 2


@pytest.mark.parametrize(
    "first",
    [
        httpx2.ReadTimeout("slow"),
        httpx2.ReadError("cut off"),
        httpx2.WriteTimeout("slow"),
        httpx2.RemoteProtocolError("cut off"),
        refusal(500, "internal_server_error"),
        refusal(502, "model_call_failed"),
        httpx2.Response(504),
    ],
    ids=["slow", "cut off", "slow upload", "hung up", "500", "502", "504"],
)
def test_it_never_pays_twice_if_sarvam_may_have_done_the_work(
    client: TestClient, first: httpx2.Response | Exception
) -> None:
    sent = answer_with(first, httpx2.Response(200, json=SPEECH))

    response = send(client)

    assert len(sent) == 1
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "sarvam_unavailable"
    assert response.json()["error"]["retry"] is True


@pytest.mark.parametrize("status", [402, 403])
def test_no_credits_or_a_wrong_key_is_not_tried_again(client: TestClient, status: int) -> None:
    sent = answer_with(refusal(status, "some_error"))

    assert send(client).json()["error"]["code"] == "sarvam_unavailable"
    assert len(sent) == 1


def test_without_a_key_sarvam_is_never_called(client: TestClient) -> None:
    sent = answer_with(key="")

    response = send(client)

    assert response.status_code == 503
    assert response.json()["error"]["retry"] is False
    assert sent == []


def test_logs_have_no_key_or_transcript(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="app")
    answer_with(
        refusal(503, "model_overloaded"), httpx2.Response(200, json=SPEECH), key="secret-key"
    )

    send(client)

    assert "model_overloaded" in caplog.text
    assert "secret-key" not in caplog.text
    assert SPEECH["transcript"] not in caplog.text
