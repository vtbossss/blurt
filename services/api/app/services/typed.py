"""Finding the language of what someone typed. Their words stay exactly as they are.

A recap needs the language. Saaras tells us for speech, but for typed words we have to look.
"""

import logging
from collections import Counter
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Sarvam, Transcript, unavailable
from app.services.takeaways import LANGUAGES

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "language.md").read_text()
MAX_TOKENS = 50
ANOTHER = "another language"

# Where the letters of a script are, and its only language. Hindi and Marathi share theirs, so
# there Sarvam has to look
HINDI_OR_MARATHI = "hi-IN or mr-IN"
SCRIPTS = {
    range(0x0900, 0x0980): HINDI_OR_MARATHI,
    range(0x0980, 0x0A00): "bn-IN",
    range(0x0A00, 0x0A80): "pa-IN",
    range(0x0A80, 0x0B00): "gu-IN",
    range(0x0B00, 0x0B80): "od-IN",
    range(0x0B80, 0x0C00): "ta-IN",
    range(0x0C00, 0x0C80): "te-IN",
    range(0x0C80, 0x0D00): "kn-IN",
    range(0x0D00, 0x0D80): "ml-IN",
}

logger = logging.getLogger(__name__)


async def read(sarvam: Sarvam, text: str) -> Transcript:
    """The same words, with their language. It is empty for one we do not speak."""
    language = _from_letters(text) or await _ask(sarvam, text)
    return Transcript(text=text, language=language)


def _from_letters(text: str) -> str | None:
    """Free, and never wrong. Nothing if the letters alone cannot tell."""
    found: Counter[str] = Counter()
    others = 0
    for letter in text:
        script = next((name for place, name in SCRIPTS.items() if ord(letter) in place), None)
        if script:
            found[script] += 1
        elif letter.isalpha():
            others += 1
    if not found:
        return None
    language, letters = found.most_common(1)[0]
    # "I loved কাবুলিওয়ালা" is English
    return language if language != HINDI_OR_MARATHI and letters > others else None


async def _ask(sarvam: Sarvam, text: str) -> str | None:
    answer = await sarvam.ask(
        "language",
        instructions=INSTRUCTIONS,
        text=f"Which language is this note in?\n\n{text}",
        answer_shape=_shape(),
        max_tokens=MAX_TOKENS,
    )
    try:
        name = Answer.model_validate_json(answer).language
    except ValidationError:
        logger.warning("Sarvam did not say which language it is")
        raise unavailable() from None
    return next((code for code, known in LANGUAGES.items() if known == name), None)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: str


def _shape() -> dict[str, Any]:
    names = {"type": "string", "enum": [*LANGUAGES.values(), ANOTHER]}
    return {
        "type": "object",
        "properties": {"language": names},
        "required": ["language"],
        "additionalProperties": False,
    }
