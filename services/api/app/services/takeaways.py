"""Turning what a reader said into short takeaways, and finding its mood."""

import asyncio
import logging
import re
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
TYPED_SAYS_MORE = 2
# From here on, Sarvam copied whole sentences unless we asked for shorter ones
A_LOT_TYPED = 300

# What Sarvam rates each note by, if there are too many. Before, we kept the last ones, and lost
# "he sold the shop and told nobody" for "the writing is slow"
HOW_MUCH_IT_MATTERS = [
    "A small detail. They would not miss it",
    "Nice to have, but something else says more",
    "One of the main things they said",
    "The heart of it: what moved them, what it says about their own life, or what they wonder most",
]
# It took 0.2 to 2.6 seconds. Nobody should wait longer only for a better choice
WAIT_FOR_RATING = 3.0
# Added to that, because it likes what happened a little more than what people wonder about it
THEIR_OWN = {"feeling": 0.3, "guess": 0.3, "question": 0.3, "idea": 0.1, "event": 0.0}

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

# A guess must not sound like a fact, but sometimes Sarvam says that it is one and leaves out the
# "I think". In these two languages we can add it: how it starts, and the words that already say it
GUESSES = {
    "en-IN": (
        "I think ",
        r"\b(think|thought|guess|feel|feeling|maybe|perhaps|probably|might|may|could|must|seems?"
        r"|sure|suspect|wonder|doubt|hope|believe|trust|expect|if)\b|\?",
    ),
    "hi-IN": (
        "मुझे लगता है ",
        r"लग|शायद|सोच|हो सकता|होगा|होगी|होंगे|शक|भरोसा|यकीन|पता नहीं|उम्मीद|मान|\?"
        r"|\b(lag|shaa?yad|soch|ho sakta|hoga|hogi|honge|shak|bharosa|yakee?n|pata nahi|umm?ee?d)",
    ),
}
SMALL_START = re.compile(r"(The|He|She|They|It|His|Her|Their|There|This|That|A|An|My)\b")
HINDI_IN_ENGLISH_LETTERS = "Mujhe lagta hai "

PUNCTUATION = ".,?!।:;\"'()\u201c\u201d\u2018\u2019"

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Notes:
    takeaways: list[str]
    mood: Mood
    # If they told something that the book teaches
    has_idea: bool = False


class Note(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str
    # Asked to leave out unrelated talk, Sarvam often kept it, or left out everything. Asked to
    # name it, it is nearly always right, and then we leave it out. The same for "I read page 1"
    about: Literal["book", "reader", "how_far_they_read", "name_of_the_chapter", "unrelated"]
    # Told how many notes there can be, Sarvam lost questions and feelings. So it writes them all,
    # and we choose by what kind they are
    kind: Literal["feeling", "guess", "question", "idea", "event"]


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
                f"Write every note in {_wanted(spoken, in_english_letters, len(transcript))}. "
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
    notes = _tidy(written.notes)
    guesses_stay = [_still_a_guess(note, language) for note in notes]
    return Notes(
        await _choose(sarvam, transcript, guesses_stay, most),
        written.mood,
        has_idea=any(note.kind == "idea" and note.about == "book" for note in notes),
    )


def _wanted(spoken: str | None, in_english_letters: bool, letters: int) -> str:
    language = spoken or "the language they spoke"
    if not in_english_letters:
        return language
    # Asked for its own sentences, Sarvam once turned the reader's tears into the character's
    wanted = f"{language}, but in English letters, with their own words spelled as they typed them"
    if letters > A_LOT_TYPED:
        wanted += (
            ". They wrote a lot, so make each note much shorter than their sentences, and leave "
            "out filler words"
        )
    return wanted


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


def _still_a_guess(note: Note, language: str | None) -> Note:
    if note.kind != "guess" or language not in GUESSES:
        return note
    start, _ = GUESSES[language]
    # In any of them, because people also say "I think" in the middle of Hindi
    if any(re.search(already, note.note, re.IGNORECASE) for _, already in GUESSES.values()):
        return note
    if language == "hi-IN" and note.note.isascii():
        start = HINDI_IN_ENGLISH_LETTERS
    said = SMALL_START.sub(lambda word: word[0].lower(), note.note, count=1)
    return note.model_copy(update={"note": start + said})


def _say_the_same(one: str, other: str) -> bool:
    if one == other:
        return True
    shorter, longer = sorted((_words(one), _words(other)), key=len)
    return len(shorter) > 1 and len(shorter & longer) >= SAME_WORDS * len(shorter)


def _words(note: str) -> set[str]:
    words = (word.strip(PUNCTUATION).casefold() for word in note.split())
    return {word for word in words if len(word) >= SHORTEST_WORD}


async def _choose(sarvam: Sarvam, transcript: str, notes: list[Note], most: int) -> list[str]:
    """The ones that matter most to them, in the order they said them."""
    if len(notes) <= most:
        return [note.note for note in notes]
    question = (
        "Someone said this about a book, for their journal. How much does this note from it matter "
        "to them? The note: "
    )
    try:
        async with asyncio.timeout(WAIT_FOR_RATING):
            scores = await sarvam.rate(
                "choice",
                about=transcript,
                questions=[question + note.note for note in notes],
                levels=HOW_MUCH_IT_MATTERS,
            )
    except (ApiError, TimeoutError):
        logger.warning("We choose the takeaways without Sarvam, because it did not rate them")
        scores = [0.0] * len(notes)

    def matters(number: int) -> tuple[float, int]:
        # If two matter the same, the later one: people often end with what they wanted to say
        return scores[number] + THEIR_OWN[notes[number].kind], number

    best = sorted(range(len(notes)), key=matters)[-most:]
    return [notes[number].note for number in sorted(best)]
