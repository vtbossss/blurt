"""Speaking a recap like a person who reads aloud: with a breath after each sentence.

Spoken in one go, every voice in every language left only about 0.3 seconds there, and one thought
ran into the next. Sarvam has no setting for it, and a new line did not help. So we ask for a recap
in pieces, and put them together.
"""

import asyncio
import logging
from subprocess import SubprocessError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.services import audio, voices
from app.services.recaps import OPENINGS, split
from app.services.voices import Voice

# In seconds. All of this is chosen by ear
AFTER_A_SENTENCE = 0.45
BEFORE_THE_NEXT_SESSION = 0.85
# Shorter ones, such as "All alone.", sound odd on their own
FEWEST_WORDS = 4
# These speak a whole session as one piece, because a sentence on its own loses its melody. Then we
# make her own pauses longer. The others are spoken sentence by sentence, and people liked them so
SPEAK_WHOLE_SESSIONS = {"roopa_hi_companion"}
# In a whole session, a longer sentence gets a longer breath. The same one each time sounds like a
# machine. In seconds, and the longest one comes after this many letters
SHORTEST_BREATH, LONGEST_BREATH, LONG_SENTENCE = 0.34, 0.58, 90

CANNOT_JOIN = (ApiError, SubprocessError)

logger = logging.getLogger(__name__)


async def speak(
    sarvam: Sarvam, text: str, language: str, mood: str, voice: Voice | None = None
) -> bytes:
    """The text as an MP3. It costs the same as in one go, because Sarvam charges for letters."""
    whole_sessions = voices.speaker(language, voice) in SPEAK_WHOLE_SESSIONS
    pieces = sessions(text, language) if whole_sessions else sentences(text)
    breaths = [breaths_in(piece) for piece in pieces] if whole_sessions else []
    if len(pieces) == 1:
        sound = await voices.speak(sarvam, text, language, mood, voice)
        if not any(breaths):
            return sound
        try:
            return await asyncio.to_thread(audio.join, [sound], [], breaths)
        except CANNOT_JOIN:
            logger.warning("A recap keeps its short pauses, because we could not change them")
            return sound
    try:
        async with asyncio.TaskGroup() as group:
            spoken = [
                group.create_task(voices.speak(sarvam, piece, language, mood, voice))
                for piece in pieces
            ]
        sounds = [task.result() for task in spoken]
        return await asyncio.to_thread(audio.join, sounds, pauses(pieces, language), breaths)
    except* CANNOT_JOIN:
        # Perhaps it was too many at once. A recap with short pauses is better than none
        logger.warning("Speaking a recap in one go, because a piece of it failed")
    return await voices.speak(sarvam, text, language, mood, voice)


def sessions(text: str, language: str) -> list[str]:
    """Everything from one session in one piece."""
    pieces: list[str] = []
    for sentence in split(text):
        if pieces and not begins_a_session(sentence, language):
            pieces[-1] += f" {sentence}"
        else:
            pieces.append(sentence)
    return pieces


def breaths_in(piece: str) -> list[audio.Breath]:
    """Where each sentence but the last ends, by its letters, and how long to wait there."""
    said = split(piece)
    letters = [len(sentence) for sentence in said]
    return [
        (
            sum(letters[:place]) / sum(letters),
            SHORTEST_BREATH
            + (LONGEST_BREATH - SHORTEST_BREATH) * min(letters[place - 1] / LONG_SENTENCE, 1),
        )
        for place in range(1, len(said))
    ]


def sentences(text: str) -> list[str]:
    pieces: list[str] = []
    for sentence in split(text):
        if pieces and min(len(sentence.split()), len(pieces[-1].split())) < FEWEST_WORDS:
            pieces[-1] += f" {sentence}"
        else:
            pieces.append(sentence)
    return pieces


def pauses(pieces: list[str], language: str) -> list[float]:
    """How long to wait before each piece but the first."""
    return [
        BEFORE_THE_NEXT_SESSION if begins_a_session(piece, language) else AFTER_A_SENTENCE
        for piece in pieces[1:]
    ]


def begins_a_session(sentence: str, language: str) -> bool:
    opening = OPENINGS[language]
    return sentence.startswith((f"{opening.then},", f"{opening.after_that},"))
