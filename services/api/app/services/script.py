"""Showing a reader's words in the letters they like to read.

Saaras writes Indian words in their own script. Some people type and read them in English letters.
Sarvam also has a service only for this, but it costs more than turning the speech into text, and
Sarvam 105B does it for a small part of that.
"""

import json
import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.schemas.text import on_one_line

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "english_letters.md").read_text()
# Enough for the longest recording and its takeaways
MAX_TOKENS = 4096
# The same words take about as many letters in either script. Far from that, some are missing or
# made up
SHORTEST, LONGEST = 0.5, 3
# Everything after this is not in English letters
LAST_LATIN_LETTER = "\u024f"

logger = logging.getLogger(__name__)


async def show(sarvam: Sarvam, texts: Sequence[str], script: str | None) -> list[str]:
    """The same texts, the way this reader likes to see them.

    One stays unchanged if that is how it is already, or if Sarvam gets it wrong.
    """
    shown = list(texts)
    if script != "latin":
        return shown
    places = [place for place, text in enumerate(texts) if _has_other_letters(text)]
    if not places:
        return shown
    try:
        answer = await sarvam.ask(
            "script",
            instructions=INSTRUCTIONS,
            text="Rewrite these in English letters:\n\n"
            + json.dumps([texts[place] for place in places], ensure_ascii=False),
            answer_shape=_shape(len(places)),
            max_tokens=MAX_TOKENS,
        )
        rewritten = Rewritten.model_validate_json(answer).texts_in_roman_script
    except (ApiError, ValidationError):
        logger.warning("An entry stays in its own script, because Sarvam did not rewrite it")
        return shown
    if len(rewritten) != len(places):
        logger.warning("An entry stays in its own script, because Sarvam lost some of it")
        return shown
    for place, text in zip(places, map(on_one_line, rewritten), strict=True):
        if _looks_right(text, texts[place]):
            shown[place] = text
        else:
            logger.warning("A text stays in its own script, because the rewritten one looks wrong")
    return shown


def letters_for(script: str | None, words: str, language: str | None) -> str | None:
    """The letters to show. On Automatic, someone who types Hindi in English letters reads it so."""
    if script is None and typed_in_english_letters(words, language):
        return "latin"
    return script


def typed_in_english_letters(words: str, language: str | None) -> bool:
    """Whether this is an Indian language in English letters."""
    return language not in {None, "en-IN"} and not _has_other_letters(words)


class Rewritten(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The name matters. When it was only "text", Sarvam gave back the script it was sent
    texts_in_roman_script: list[str]


def _shape(count: int) -> dict[str, Any]:
    """The shape Sarvam 105B must answer in: this many texts, with nothing but plain letters."""
    texts = {
        "type": "array",
        "items": {"type": "string", "pattern": "^[ -~]+$"},
        "minItems": count,
        "maxItems": count,
    }
    return {
        "type": "object",
        "properties": {"texts_in_roman_script": texts},
        "required": ["texts_in_roman_script"],
        "additionalProperties": False,
    }


def _looks_right(rewritten: str, words: str) -> bool:
    if _has_other_letters(rewritten):
        return False
    return SHORTEST <= len(rewritten) / len(words) <= LONGEST


def _has_other_letters(text: str) -> bool:
    return any(letter > LAST_LATIN_LETTER and letter.isalpha() for letter in text)
