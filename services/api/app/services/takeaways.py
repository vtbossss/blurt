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

# If two notes share this much of the words in the shorter one, they say the same
SAME_WORDS = 0.75
# Shorter words are mostly small ones, such as "the" and "में"
SHORTEST_WORD = 4

# How many takeaways there can be, for speech up to this many letters. The more they said, the more
# they may have, and pauses do not count. Letters and not words, because some languages put in one
# word what others say in three. About 2 short sentences, 1 minute and 2 minutes of talking
MOST_TAKEAWAYS = ((120, 2), (650, 3), (1300, 4))
MOST_FOR_A_LONG_TALK = 5

# People type without "umm" and second tries, so a typed letter says about this much more
TYPED_SAYS_MORE = 1.5

# Nothing but plain letters, for people who type an Indian language in English letters
ENGLISH_LETTERS = "^[ -~]+$"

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

PUNCTUATION = ".,?!।:;\"'()\u201c\u201d\u2018\u2019"

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Notes:
    takeaways: list[str]
    mood: Mood


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str
    # Asked to leave out unrelated talk, Sarvam often kept it, or left out everything. Asked to
    # name it, it is nearly always right, and then we leave it out. The same for "I read page 1"
    about: Literal["book", "reader", "how_far_they_read", "name_of_the_chapter", "unrelated"]
    # Told how many notes there can be, Sarvam lost questions and feelings. So it writes them all,
    # and we choose by what kind they are
    kind: Literal["feeling", "guess", "question", "idea", "event"]

    @property
    def is_a_thought(self) -> bool:
        """What people want to remember, more than what happened."""
        return self.kind != "event"


class Answer(BaseModel):
    """The shape Sarvam 105B must answer in."""

    model_config = ConfigDict(extra="forbid")

    # First, so we still have it if the answer stops early
    mood: Mood
    notes: list[Note]


async def write(
    sarvam: Sarvam,
    transcript: str,
    language: str | None,
    *,
    typed: bool = False,
    in_english_letters: bool = False,
) -> Notes:
    """What the reader said, in a few short takeaways. None at all if Sarvam fails.

    `in_english_letters` is for someone who typed an Indian language that way. Their own words then
    stay as they are. Written in native script and back, "dadu" once became "dada".

    By now their words are already text, and that matters most. So a problem here must never
    lose the entry.
    """
    spoken = LANGUAGES.get(language or "")
    try:
        answer = await sarvam.ask(
            "takeaways",
            instructions=INSTRUCTIONS,
            # Not the book's title: then it could add things it knows about the book
            text=(
                f"Write every note in {_wanted(spoken, in_english_letters)}. "
                f"The reader said:\n\n{transcript}"
            ),
            answer_shape=_shape(spoken, in_english_letters),
            max_tokens=MAX_TOKENS,
        )
        written = Answer.model_validate(_whole_notes(from_json(answer, allow_partial=True)))
    except (ApiError, ValueError):
        logger.warning("An entry gets no takeaways, because Sarvam did not write them")
        return Notes(takeaways=[], mood="neutral")
    most = most_takeaways(transcript, typed=typed)
    return Notes(_choose(_tidy(written.notes), most), written.mood)


def _wanted(spoken: str | None, in_english_letters: bool) -> str:
    language = spoken or "the language they spoke"
    if in_english_letters:
        return (
            f"{language}, but in English letters, with their own words spelled as they typed them"
        )
    return language


def most_takeaways(transcript: str, *, typed: bool = False) -> int:
    said = len(on_one_line(transcript)) * (TYPED_SAYS_MORE if typed else 1)
    return next((most for letters, most in MOST_TAKEAWAYS if said <= letters), MOST_FOR_A_LONG_TALK)


def _shape(spoken: str | None, in_english_letters: bool) -> dict[str, Any]:
    """The shape Sarvam 105B must answer in.

    The name of the note says its language. Without it, Sarvam wrote English notes for people who
    mix Hindi and English.
    """
    shape = Answer.model_json_schema()
    # Even small talk is a note, about something unrelated. Allowed to write none, Sarvam did so for
    # real thoughts too
    shape["properties"]["notes"]["minItems"] = 1
    if spoken:
        note = shape["$defs"]["Note"]
        name = f"note_in_{spoken}"
        if in_english_letters:
            name += "_in_English_letters"
            note["properties"]["note"]["pattern"] = ENGLISH_LETTERS
        note["properties"] = {name: note["properties"].pop("note")} | note["properties"]
        note["required"] = [name, *(field for field in note["required"] if field != "note")]
    return shape


def _whole_notes(answer: Any) -> Any:
    """If the end is missing, keep every note before it.

    Without this, one note that stopped halfway made us lose them all.
    """
    match answer:
        case {"notes": [*notes]}:
            notes = [_plain(note) for note in notes]
            match notes:
                case [*before, {"note": str(), "about": str()} as last]:
                    notes = [*before, {"kind": "event"} | last]
                case [*before, dict()]:
                    notes = before
            return answer | {"notes": notes}
    return answer


def _plain(note: Any) -> Any:
    """Every language in the same field again."""
    if not isinstance(note, dict):
        return note
    return {"note" if name.startswith("note_in_") else name: said for name, said in note.items()}


def _tidy(notes: list[Note]) -> list[Note]:
    """Without unrelated talk, and with nothing twice."""
    notes = [
        note.model_copy(update={"note": text})
        for note in notes
        if (text := on_one_line(note.note)) and note.about != "unrelated"
    ]
    # "I read two pages" is only worth keeping if they said nothing else. But if they felt
    # something about it, that is a thought
    if any(note.about in {"book", "reader"} for note in notes):
        notes = [
            note for note in notes if note.about in {"book", "reader"} or note.kind == "feeling"
        ]
    tidy: list[Note] = []
    for note in notes:
        # People come back to the same thing. Keep the one that says more
        same = [other for other in tidy if _say_the_same(note.note, other.note)]
        if any(len(other.note) >= len(note.note) for other in same):
            continue
        tidy = [other for other in tidy if other not in same]
        tidy.append(note)
    return tidy


def _say_the_same(one: str, other: str) -> bool:
    if one == other:
        return True
    shorter, longer = sorted((_words(one), _words(other)), key=len)
    return len(shorter) > 1 and len(shorter & longer) >= SAME_WORDS * len(shorter)


def _words(note: str) -> set[str]:
    words = (word.strip(PUNCTUATION).casefold() for word in note.split())
    return {word for word in words if len(word) >= SHORTEST_WORD}


def _choose(notes: list[Note], most: int) -> list[str]:
    """Their own thoughts before what happened, in the order they said it. If there are too many,
    the later ones, because people often end with what they wanted to say.
    """
    best = sorted(range(len(notes)), key=lambda number: (notes[number].is_a_thought, number))
    return [notes[number].note for number in sorted(best[-most:])]
