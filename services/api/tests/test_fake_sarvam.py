import httpx2
import pytest
from fastapi.testclient import TestClient

from app.clients import fake_sarvam, sarvam
from app.clients.fake_sarvam import SPEECH
from app.core.settings import Settings, load_settings
from app.main import app
from tests.sounds import recording

pytestmark = pytest.mark.usefixtures("tables")


def send(client: TestClient, audio: bytes) -> dict[str, str]:
    token = client.post("/v1/readers").json()["token"]
    response = client.post(
        "/v1/transcripts",
        files={"audio": ("a.wav", audio, "audio/wav")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body: dict[str, str] = response.json()
    return body


def test_the_same_recording_gets_the_same_answer() -> None:
    with TestClient(app) as client:
        first, second = send(client, recording()), send(client, recording())

    assert first == second
    assert (first["language"], first["text"]) in SPEECH


def test_different_recordings_show_every_language() -> None:
    with TestClient(app) as client:
        languages = {send(client, recording(0.1, 100 + n))["language"] for n in range(30)}

    assert languages == {language for language, _ in SPEECH}


def test_a_laptop_with_a_key_still_uses_the_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SARVAM_API_KEY", "a-real-key")

    with TestClient(app) as client:
        assert send(client, recording())["text"] in {text for _, text in SPEECH}


def test_it_is_real_unless_we_ask_for_the_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SARVAM_MODE")

    assert Settings().sarvam_mode == "real"


def test_real_without_a_key_never_gives_made_up_words(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SARVAM_MODE", "real")
    monkeypatch.setenv("SARVAM_API_KEY", "")

    with TestClient(app) as client:
        token = client.post("/v1/readers").json()["token"]
        response = client.post(
            "/v1/transcripts",
            files={"audio": ("a.wav", recording(), "audio/wav")},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "sarvam_unavailable"


def test_a_wrong_mode_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SARVAM_MODE", "maybe")

    with pytest.raises(RuntimeError, match="SARVAM_MODE"):
        load_settings()


@pytest.mark.parametrize(
    ("answer", "status", "code"),
    [
        ("silence", 422, "no_speech"),
        ("busy", 503, "sarvam_unavailable"),
        ("slow", 503, "sarvam_unavailable"),
        ("unreachable", 503, "sarvam_unavailable"),
        ("no_credits", 503, "sarvam_unavailable"),
    ],
)
def test_it_can_fail_on_purpose(
    monkeypatch: pytest.MonkeyPatch, answer: str, status: int, code: str
) -> None:
    monkeypatch.setenv("FAKE_SARVAM", answer)
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    monkeypatch.setattr(fake_sarvam, "TIMEOUT", httpx2.Timeout(0.01))

    with TestClient(app) as client:
        token = client.post("/v1/readers").json()["token"]
        response = client.post(
            "/v1/transcripts",
            files={"audio": ("a.wav", recording(), "audio/wav")},
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == status
    assert response.json()["error"]["code"] == code
