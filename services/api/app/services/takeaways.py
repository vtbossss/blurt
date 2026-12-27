"""Turning what a reader said into short takeaways, and finding its mood."""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from pydantic_core import from_json

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.schemas.entries import Mood
from app.schemas.text import on_one_line

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "takeaways.md").read_text()
# Far more than notes need, even in scripts that use many tokens. It only stops a runaway answer
MAX_TOKENS = 2048

# In letters. Longer than this, a takeaway is hard to read at a glance
LONGEST_JOINED = 220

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
    # The same thought as the note before. Asked to join them itself, Sarvam rarely did, or
    # changed the reader's words
    goes_on: bool


class Answer(BaseModel):
    """The shape Sarvam 105B must answer in."""

    model_config = ConfigDict(extra="forbid")

    # First, so we still have it if the answer stops early
    mood: Mood
    notes: list[Note]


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
        written = Answer.model_validate(_whole_notes(from_json(answer, allow_partial=True)))
    except (ApiError, ValueError):
        logger.warning("An entry gets no takeaways, because Sarvam did not write them")
        return Notes(takeaways=[], mood="neutral")
    return Notes(_join(written.notes), written.mood)


def _whole_notes(answer: Any) -> Any:
    """If the end is missing, keep every note before it.

    Without this, one note that stopped halfway made us lose them all.
    """
    match answer:
        case {"notes": [*before, {"note": str(), "about": str()} as last]}:
            return answer | {"notes": [*before, {"goes_on": False} | last]}
        case {"notes": [*before, dict()]}:
            return answer | {"notes": before}
    return answer


def _join(notes: list[Note]) -> list[str]:
    """One takeaway for each thought, without unrelated talk, and with nothing twice."""
    takeaways: list[str] = []
    seen: set[str] = set()
    after_a_kept_note = False
    for note in notes:
        text = on_one_line(note.note)
        if note.about == "unrelated" or not text or text in seen:
            after_a_kept_note = after_a_kept_note and note.about != "unrelated"
            continue
        seen.add(text)
        if note.goes_on and after_a_kept_note:
            before = takeaways[-1]
            joined = f"{before}, {text}" if before[-1].isalnum() else f"{before} {text}"
            if len(joined) <= LONGEST_JOINED:
                takeaways[-1] = joined
                continue
        takeaways.append(text)
        after_a_kept_note = True
    return takeaways
