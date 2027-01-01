import asyncio
import json
from base64 import b64encode
from typing import get_args

import httpx2
import pytest

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.core import usage
from app.core.errors import ApiError
from app.core.usage import SarvamCall
from app.schemas.entries import Mood
from app.services import voices
from app.services.takeaways import LANGUAGES
from app.services.voices import Voice

TEXT = "पिछली बार, आपको डर लगा।"


def sound(*audios: str) -> httpx2.Response:
    return httpx2.Response(200, json={"request_id": "1", "audios": audios})


MP3 = sound(b64encode(b"an MP3").decode())


def speak(
    *answers: httpx2.Response | Exception, mood: str = "neutral", voice: Voice | None = None
) -> tuple[bytes, list[dict[str, object]], list[SarvamCall]]:
    """What came back, what we sent, and what it used."""
    sent = []
    left = iter(answers)

    def answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url == "https://api.sarvam.ai/text-to-speech"
        sent.append(json.loads(request.content))
        given = next(left)
        if isinstance(given, Exception):
            raise given
        return given

    async def ask() -> tuple[bytes, list[SarvamCall]]:
        used = usage.start()
        client = Sarvam("key", transport=httpx2.MockTransport(answer))
        try:
            return await voices.speak(client, TEXT, "hi-IN", mood, voice), used.calls
        finally:
            await client.close()

    mp3, calls = asyncio.run(ask())
    return mp3, sent, calls


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)


def test_a_recap_becomes_an_mp3() -> None:
    mp3, [sent], [call] = speak(MP3)

    assert mp3 == b"an MP3"
    assert sent == {
        "text": TEXT,
        "language_code": "hi-IN",
        "model": voices.MODEL,
        "speaker": "roopa_hi_companion",
        "pace": 0.97,
        "temperature": 0.5,
        "output_audio_codec": "mp3",
        "speech_sample_rate": 24000,
    }
    assert (call.job, call.model, call.language) == ("voice", voices.MODEL, "hi-IN")
    # Sarvam charges for letters
    assert (call.unit, call.amount_in, call.amount_out) == ("characters", len(TEXT), None)


@pytest.mark.parametrize(
    ("voice", "speaker"),
    [
        (None, "roopa_hi_companion"),
        ("woman", "roopa_hi_companion"),
        ("man", "anand_hi_documentary"),
    ],
)
def test_the_reader_chooses_a_woman_or_a_man_when_speaking(
    voice: Voice | None, speaker: str
) -> None:
    _, [sent], _ = speak(MP3, voice=voice)

    assert sent["speaker"] == speaker


def test_every_language_has_two_voices_made_for_it() -> None:
    assert set(voices.VOICES) == set(LANGUAGES)
    for language, pair in voices.VOICES.items():
        assert pair.woman != pair.man
        for speaker in (pair.woman, pair.man):
            # Sarvam's voices call Odia "or"
            assert speaker.split("_")[1] == language[:2].replace("od", "or")


def test_the_mood_changes_the_voice_a_little() -> None:
    delivery = {}
    for mood in get_args(Mood):
        _, [sent], _ = speak(MP3, mood=mood)
        delivery[mood] = (sent["pace"], sent["temperature"])

    assert delivery["sad"] == delivery["calm"] == delivery["romantic"] == (0.92, 0.5)
    assert delivery["tense"] == delivery["happy"] == delivery["funny"] == (1.02, 0.6)
    assert delivery["neutral"] == delivery["curious"] == (0.97, 0.5)


def test_a_slower_voice_gets_fewer_letters() -> None:
    normal, sad, tense = (voices.letters_in(30, "hi-IN", m) for m in ("neutral", "sad", "tense"))

    assert sad < normal
    # A faster one does not get more, so it stays under its time
    assert tense == normal


def test_every_language_has_a_speed() -> None:
    assert set(voices.LETTERS_PER_SECOND) == set(LANGUAGES)
    for language in LANGUAGES:
        # Nobody speaks much slower or faster than this
        assert 300 < voices.letters_in(30, language, "neutral") < 600


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.Response(400),
        httpx2.Response(402),
        httpx2.Response(500),
        httpx2.ReadTimeout("slow"),
        httpx2.Response(200, text="not JSON"),
        httpx2.Response(200, json={"other": 1}),
        sound(),
        sound(""),
        sound("not base64!"),
    ],
)
def test_a_problem_is_not_paid_for_twice(answer: httpx2.Response | Exception) -> None:
    with pytest.raises(ApiError) as problem:
        # A second try would fail in another way, because there is no answer left
        speak(answer)

    assert problem.value.code == "sarvam_unavailable"


def test_it_tries_once_more_if_sarvam_was_busy() -> None:
    mp3, sent, _ = speak(httpx2.Response(429), MP3)

    assert mp3 == b"an MP3"
    assert len(sent) == 2


def test_the_free_fake_makes_a_short_sound() -> None:
    async def ask() -> bytes:
        fake = create_fake_sarvam()
        try:
            return await voices.speak(fake, TEXT, "hi-IN", "neutral")
        finally:
            await fake.close()

    mp3 = asyncio.run(ask())

    # How an MP3 starts, with or without a label in front
    assert mp3.startswith((b"ID3", b"\xff\xf3", b"\xff\xfb"))


def test_every_voice_we_use_says_if_it_is_a_woman_or_a_man() -> None:
    for pair in voices.VOICES.values():
        assert (voices.kind(pair.woman), voices.kind(pair.man)) == ("woman", "man")


@pytest.mark.parametrize(
    ("speaker", "voice", "fits"),
    [
        ("roopa_hi_companion", "woman", True),
        ("roopa_hi_companion", "man", False),
        # We changed these on Dec 28, 2026. Their recaps stay as they are
        ("aditi_en_stories", "woman", True),
        ("shubh_hi_stories_mixed", "man", True),
        ("shubh_hi_stories_mixed", "woman", False),
        # We cannot know, so we do not pay to speak it again
        ("someone_else", "man", True),
        (None, "woman", True),
    ],
)
def test_a_saved_recap_fits_the_voice_they_want(
    speaker: str | None, voice: Voice, fits: bool
) -> None:
    assert voices.fits(speaker, voice) is fits
