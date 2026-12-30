"""Speaking a recap like a person who reads aloud: with a breath after each sentence.

Spoken in one go, every voice in every language left only about 0.3 seconds there, and one thought
ran into the next. Sarvam has no setting for it, and a new line did not help. So each sentence is
spoken on its own, and we put them together.
"""

import asyncio
import logging

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.services import audio, voices
from app.services.recaps import OPENINGS, split
from app.services.voices import Voice

# In seconds. Chosen by ear
AFTER_A_SENTENCE = 0.45
BEFORE_THE_NEXT_SESSION = 0.85
# Shorter ones, such as "All alone.", sound odd on their own
FEWEST_WORDS = 4

logger = logging.getLogger(__name__)


async def speak(
    sarvam: Sarvam, text: str, language: str, mood: str, voice: Voice | None = None
) -> bytes:
    """The text as an MP3. It costs the same as in one go, because Sarvam charges for letters."""
    pieces = sentences(text)
    if len(pieces) > 1:
        try:
            async with asyncio.TaskGroup() as group:
                spoken = [
                    group.create_task(voices.speak(sarvam, piece, language, mood, voice))
                    for piece in pieces
                ]
            sounds = [task.result() for task in spoken]
            return await asyncio.to_thread(audio.join, sounds, pauses(pieces, language))
        except* ApiError:
            # Perhaps it was too many at once. A recap without pauses is better than none
            logger.warning("Speaking a recap in one go, because a sentence of it failed")
    return await voices.speak(sarvam, text, language, mood, voice)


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
    opening = OPENINGS[language]
    next_session = (f"{opening.then},", f"{opening.after_that},")
    return [
        BEFORE_THE_NEXT_SESSION if piece.startswith(next_session) else AFTER_A_SENTENCE
        for piece in pieces[1:]
    ]
