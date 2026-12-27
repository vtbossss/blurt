"""Showing a reader's words in the letters they like to read.

Saaras writes Indian words in their own script. Some people type and read them in English letters.
Sarvam also has a service only for this, but it costs more than turning the speech into text, and
Sarvam 105B does it for a small part of that.
"""

import logging
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.schemas.text import on_one_line

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "english_letters.md").read_text()
# Enough for the longest recording
MAX_TOKENS = 4096
# The same words take about as many letters in either script. Far from that, some are missing or
# made up
SHORTEST, LONGEST = 0.5, 3
# Everything after this is not in English letters
LAST_LATIN_LETTER = "\u024f"

logger = logging.getLogger(__name__)


class Rewritten(BaseModel):
    """The shape Sarvam 105B must answer in."""

    model_config = ConfigDict(extra="forbid")

    text: str


async def show(sarvam: Sarvam, words: str, script: str | None) -> str:
    """The same words, the way this reader likes to see them.

    Unchanged if that is how they are already, or if Sarvam fails.
    """
    if script != "latin" or not _has_other_letters(words):
        return words
    try:
        answer = await sarvam.ask(
            "script",
            instructions=INSTRUCTIONS,
            text=f"Rewrite this in English letters:\n\n{words}",
            answer_shape=Rewritten.model_json_schema(),
            max_tokens=MAX_TOKENS,
        )
        shown = on_one_line(Rewritten.model_validate_json(answer).text)
    except (ApiError, ValidationError):
        logger.warning("An entry stays in its own script, because Sarvam did not rewrite it")
        return words
    if _has_other_letters(shown) or not SHORTEST <= len(shown) / len(words) <= LONGEST:
        logger.warning("An entry stays in its own script, because the rewritten text looks wrong")
        return words
    return shown


def _has_other_letters(text: str) -> bool:
    return any(letter > LAST_LATIN_LETTER and letter.isalpha() for letter in text)
