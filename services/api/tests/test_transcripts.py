import logging
from collections.abc import Callable, Iterator

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.api.routes.transcripts import MAX_BYTES
from app.clients import sarvam
from app.clients.sarvam import Sarvam
from app.main import app

pytestmark = pytest.mark.usefixtures("tables")

Handler = Callable[[httpx2.Request], httpx2.Response]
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

    app.state.sarvam = Sarvam(key, transport=httpx2.MockTransport(handler))
    return sent


def refusal(status: int, code: str, message: str = "") -> httpx2.Response:
    return httpx2.Response(status, json={"error": {"code": code, "message": message}})


def send(client: TestClient, audio: bytes = b"sound", kind: str = "audio/x-m4a") -> httpx2.Response:
    return client.post("/v1/transcripts", files={"audio": ("My diary.m4a", audio, kind)})


def test_speech_becomes_text(client: TestClient) -> None:
    sent = answer_with(httpx2.Response(200, json=SPEECH))

    response = send(client)

    assert response.status_code == 200
    assert response.json() == {"text": "मुझे ending पसंद आई", "language": "hi-IN"}
    assert str(sent[0].url) == "https://api.sarvam.ai/speech-to-text"
    assert sent[0].headers["api-subscription-key"] == "fake"
    assert b"saaras:v4" in sent[0].content
    assert b"sound" in sent[0].content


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


def test_browser_details_are_removed_from_the_audio_type(client: TestClient) -> None:
    sent = answer_with(httpx2.Response(200, json=SPEECH))

    send(client, kind="audio/webm;codecs=opus")

    assert b"Content-Type: audio/webm\r\n" in sent[0].content


def test_silence_is_no_speech(client: TestClient) -> None:
    answer_with(httpx2.Response(200, json={"transcript": " ", "language_code": None}))

    response = send(client)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "no_speech"


def test_a_long_recording_is_refused(client: TestClient) -> None:
    message = "Audio duration exceeds the maximum limit of 30 seconds"
    answer_with(refusal(400, "invalid_request_error", message))

    response = send(client)

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "audio_too_long"


def test_a_file_that_is_not_audio_is_refused(client: TestClient) -> None:
    answer_with(refusal(400, "invalid_request_error", "Failed to read the file"))

    response = send(client)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "audio_unreadable"


@pytest.mark.parametrize(
    ("audio", "code"),
    [(b"", "audio_unreadable"), (b"x" * (MAX_BYTES + 1), "audio_too_long")],
    ids=["empty", "very large"],
)
def test_bad_files_never_reach_sarvam(client: TestClient, audio: bytes, code: str) -> None:
    sent = answer_with()

    response = send(client, audio)

    assert response.json()["error"]["code"] == code
    assert sent == []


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

    assert send(client).status_code == 200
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
