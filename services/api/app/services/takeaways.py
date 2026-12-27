"""Turning what a reader said into short takeaways, and finding its mood."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.schemas.entries import Mood
from app.schemas.text import on_one_line

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "takeaways.md").read_text()
# Far more than notes need, even in scripts that use many tokens. It only stops a runaway answer
MAX_TOKENS = 2048

# The languages Sarvam 105B knows. It takes no language code, so we name the language
LANGUAGES = {
    "bn-IN": "Bengali",
    "en-IN": "English",
    "gu-IN": "Gujarati",
    "hi-IN": "Hindi",
    "kn-IN": "Kannada",
    "ml-IN": "Malayalam",
    "mr-IN": "Marathi",
    "od-IN": "Odia",
    "pa-IN": "Punjabi",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
}

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Notes:
    takeaways: list[str]
    mood: Mood


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str
    # Asked to leave out unrelated talk, Sarvam often kept it, or left out everything. Asked to
    # name it, it is nearly always right, and then we leave it out
    about: Literal["book", "reader", "unrelated"]


class Answer(BaseModel):
    """The shape Sarvam 105B must answer in."""

    model_config = ConfigDict(extra="forbid")

    notes: list[Note]
    mood: Mood


async def write(sarvam: Sarvam, transcript: str, language: str | None) -> Notes:
    """Takeaways in the reader's own words. None at all if Sarvam fails.

    By now their words are already text, and that matters most. So a problem here must never
    lose the entry.
    """
    spoken = LANGUAGES.get(language or "", "the language they spoke")
    try:
        answer = await sarvam.ask(
            "takeaways",
            instructions=INSTRUCTIONS,
            # Not the book's title: then it could add things it knows about the book
            text=f"Write the notes in {spoken}. The reader said:\n\n{transcript}",
            answer_shape=Answer.model_json_schema(),
            max_tokens=MAX_TOKENS,
        )
        written = Answer.model_validate_json(answer)
    except (ApiError, ValidationError):
        logger.warning("An entry gets no takeaways, because Sarvam did not write them")
        return Notes(takeaways=[], mood="neutral")
    tidy = (on_one_line(note.note) for note in written.notes if note.about != "unrelated")
    # Nothing twice
    return Notes(list(dict.fromkeys(note for note in tidy if note)), written.mood)
