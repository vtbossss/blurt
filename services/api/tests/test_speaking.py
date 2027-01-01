"""A recap is spoken sentence by sentence, with a breath in between."""

import asyncio
import json
from base64 import b64encode
from itertools import pairwise
from subprocess import SubprocessError

import httpx2
import pytest

from app.clients import sarvam
from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.services import audio, speaking, voices
from app.services.recaps import OPENINGS
from app.services.takeaways import LANGUAGES
from tests.sounds import hum, recording, silence

TEXT = "At first, he ran away from home. You felt sorry for him. Then, he came back to her."


def speak(
    text: str, *, fail: int = 0, language: str = "en-IN", sound: bytes | None = None
) -> tuple[bytes, list[str]]:
    """The sound, and each text we sent. The first `fail` of them get no sound."""
    sent: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        sent.append(json.loads(request.content)["text"])
        if len(sent) <= fail:
            return httpx2.Response(500)
        return httpx2.Response(200, json={"audios": [b64encode(sound or recording(1)).decode()]})

    async def ask() -> bytes:
        client = Sarvam("key", transport=httpx2.MockTransport(answer))
        try:
            return await speaking.speak(client, text, language, "neutral")
        finally:
            await client.close()

    return asyncio.run(ask()), sent


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)


def silences(mp3: bytes) -> list[float]:
    """The seconds between the sounds in it."""
    sound = audio._open(mp3)
    step = audio.RATE // 100
    loud = [n for n in range(0, len(sound), step) if max(map(abs, sound[n : n + step])) > 1000]
    return [
        round((after - before) / audio.RATE, 1)
        for before, after in pairwise(loud)
        if after - before > 10 * step
    ]


def test_there_is_a_breath_after_each_sentence_and_a_longer_one_before_the_next_session() -> None:
    mp3, sent = speak(TEXT)

    first, second, third = (
        "ran away from home.",
        "You felt sorry for him.",
        "Then, he came back to her.",
    )
    assert set(sent) == {f"At first, he {first}", second, third}
    after_one, before_the_next = silences(mp3)
    assert 0.4 <= after_one <= 0.6
    assert 0.8 <= before_the_next <= 1


def test_one_sentence_is_spoken_as_it_is() -> None:
    mp3, sent = speak("Last time, you laughed.")

    assert (mp3, sent) == (recording(1), ["Last time, you laughed."])


def test_a_very_short_sentence_is_not_spoken_on_its_own() -> None:
    first, second = "You remembered your first day. All alone.", "Then he left the house."

    assert speaking.sentences(f"{first} {second}") == [first, second]


def test_if_a_sentence_fails_the_recap_is_spoken_in_one_go() -> None:
    mp3, sent = speak(TEXT, fail=1)

    assert mp3 == recording(1)
    assert sent[-1] == TEXT


def test_if_that_fails_too_there_is_no_sound() -> None:
    with pytest.raises(ApiError) as problem:
        speak(TEXT, fail=100)

    assert problem.value.code == "sarvam_unavailable"


def test_every_language_has_a_longer_breath_before_the_next_session() -> None:
    for language in LANGUAGES:
        opening = OPENINGS[language]
        pieces = ["a.", "b.", f"{opening.then}, c.", f"{opening.after_that}, d."]
        assert speaking.pauses(pieces, language) == [0.45, 0.85, 0.85]


def test_the_sentences_are_equally_loud() -> None:
    quiet = audio.to_wav(type(hum(1))("h", (value // 4 for value in hum(1))))

    sound = audio._open(audio.join([recording(1), quiet], [0.5]))

    first, second = max(sound[: audio.RATE // 2]), max(sound[-audio.RATE // 2 :])
    assert first == pytest.approx(second, rel=0.1)


def test_a_sound_with_nothing_in_it_is_no_problem() -> None:
    assert audio.length(audio.join([recording(1), audio.to_wav(silence(1))], [0.5]), 10) > 1


HINDI = "शुरुआत में, वो घर से भाग गया। आपको उस पर दया आई। फिर, वो वापस आ गया। आप बहुत खुश हुए।"


def test_the_hindi_woman_speaks_a_whole_session_as_one_piece() -> None:
    """A sentence on its own loses its melody."""
    # Two sentences with the short pause that Sarvam makes, and an even shorter one at a comma
    spoken = audio.to_wav(hum(0.4) + silence(0.12) + hum(1.2) + silence(0.25) + hum(1.4))

    mp3, sent = speak(HINDI, language="hi-IN", sound=spoken)

    assert set(sent) == {
        "शुरुआत में, वो घर से भाग गया। आपको उस पर दया आई।",
        "फिर, वो वापस आ गया। आप बहुत खुश हुए।",
    }
    comma, first, before_the_next, comma_again, second = silences(mp3)
    # Only the pause at the end of a sentence gets longer
    assert comma == comma_again == 0.1
    assert first >= 0.4
    assert second >= 0.4
    assert 0.8 <= before_the_next <= 1


def test_only_the_hindi_woman_does() -> None:
    for language, pair in voices.VOICES.items():
        for speaker in (pair.woman, pair.man):
            chosen = (language, speaker) == ("hi-IN", pair.woman)
            assert (speaker in speaking.SPEAK_WHOLE_SESSIONS) is chosen


def test_a_longer_sentence_gets_a_longer_breath() -> None:
    [(where, after_a_short_one), (_, after_a_long_one)] = speaking.breaths_in(
        f"वो गया। {'वो बहुत दूर ' * 10}गया। वो आया।"
    )

    assert where < 0.1
    assert after_a_short_one < 0.4
    assert after_a_long_one == pytest.approx(0.58)


def test_without_enough_pauses_the_voice_stays_as_it_is() -> None:
    """Better than a break in the middle of a word."""
    joined = audio.join([recording(2)], [], [[(0.5, 0.6)]])

    assert audio.length(joined, 10) == pytest.approx(2, abs=0.2)


def test_one_session_that_fails_is_not_tried_again() -> None:
    with pytest.raises(ApiError):
        speak("वो घर से भाग गया। आपको उस पर दया आई।", language="hi-IN", fail=1)


@pytest.mark.parametrize("text", [HINDI, "वो घर से भाग गया। आपको उस पर दया आई।"])
def test_if_we_cannot_join_it_there_is_still_a_sound(
    text: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    def broken(*_: object) -> bytes:
        raise SubprocessError

    monkeypatch.setattr(audio, "join", broken)

    mp3, _ = speak(text, language="hi-IN")

    assert mp3 == recording(1)
