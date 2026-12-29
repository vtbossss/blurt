"""What a book says about someone's thoughts. Help, and never a grade.

It compares their words with ideas that we know: our own list for the book, or a photo of a page.
Without those, it asks them one question from their own journal. It never changes a recap.
"""

import asyncio
import logging
import re
import unicodedata
from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager, nullcontext
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, TypeAdapter, ValidationError

from app.clients.sarvam import Question, Sarvam
from app.core.errors import ApiError, not_found
from app.repositories import books, entries
from app.repositories.books import SavedBook
from app.repositories.database import Sessions
from app.repositories.tables import Entry, Reader
from app.schemas.text import on_one_line
from app.services import idea_lists, ideas, photos
from app.services.idea_lists import IdeaWriter
from app.services.limits import CheckLimits, PhotoLimits, count_photo, photos_left
from app.services.script import letters_for, show
from app.services.takeaways import LANGUAGES
from app.services.typed import from_letters

PROMPTS = Path(__file__).parent.parent / "prompts"
PAGE_IDEAS = (PROMPTS / "page_ideas.md").read_text()
QUESTION = (PROMPTS / "question.md").read_text()
WORDS = (PROMPTS / "check_words.md").read_text()
MAX_TOKENS = 1024
# Four ideas took up to 150 in every language. This only stops an answer that never ends
TOKENS_FOR_AN_IDEA = 100
ENGLISH = "en-IN"

# How likely it must be. Staying silent is better than telling someone the wrong thing. These come
# from 52 made-up entries in 6 languages: `make api-check-samples`
SURE = 0.75
# If they may be telling about themselves. "My grandfather was a happy farmer" got 0.89 for an idea
# about happiness, and real ones got 0.94 or more
SURE_OF_THEIR_VIEW = 0.9
SURE_OF_THE_REVERSE = 0.8
# Up to here, they may have said it in another way. So never tell it to them as new
MAYBE = 0.25

MOST_GOT = 3
MOST_FROM_A_LIST = 1
MOST_FROM_A_PAGE = 3
# The newest words, so a long journal does not cost more and more
MOST_LETTERS = 6000
MOST_NOTES = 12
LONGEST_QUESTION = 250
NUMBER = re.compile(r"^\d+[.)]\s*")
# A page with less than this has no summary on it
SHORTEST_PAGE = 60

SAID = Question(
    'Does the reader tell this point of the book: "{idea}"?',
    "They tell this same point as something the book says, or as something they learned or will do "
    "now. Their own words, a part of it or an example are enough.",
    "They talk about something else, only name the topic, only ask or wonder about it, or tell "
    "about their own life or family. A point that only fits with what they say does not count.",
)
OTHER_WAY_ROUND = Question(
    'Does the reader say that the book claims the reverse of this: "{idea}"?',
    "They tell what the book says, and it is clearly the reverse of this point.",
    "They agree with this point, tell something else, disagree with the book, or speak of their "
    "own life, feelings, hopes or opinions.",
)
OWN_VIEW = Question(
    "Does the reader give their own opinion or tell about their own life, and not what the book "
    "says?",
    "They disagree with the book, say what they think or like themselves, or tell something from "
    "their own life.",
    "They tell what the book or its author says, or something they learned from it.",
)
# From here on, there is nothing to look at again: an opinion is never wrong. Opinions got 0.93 or
# more, and what the book says 0.11 or less
MAY_BE_THEIR_VIEW = 0.3

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Check:
    kind: Literal["ideas", "question", "nothing"] = "nothing"
    got: list[str] = field(default_factory=list)
    look_again: str | None = None
    also: list[str] = field(default_factory=list)
    question: str | None = None
    about: str | None = None
    about_entry_id: UUID | None = None
    photos_left: int = 0


@dataclass(frozen=True)
class Matches:
    """Places in a list of ideas."""

    got: list[int]
    look_again: int | None
    # They have not spoken about these, not even nearly
    new: list[int]


class PageIdeas(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ideas: list[str]


async def check(
    sarvam: Sarvam,
    sessions: Sessions,
    limits: CheckLimits,
    photo_limits: PhotoLimits,
    writer: IdeaWriter,
    reader: Reader,
    address: str,
    book_id: UUID,
    entry_id: UUID | None,
) -> Check:
    """Look at one entry, or at everything they said about the book."""
    book, said = await _journal(sessions, reader.id, book_id)
    chosen = [entry for entry in said if entry.id == entry_id] if entry_id else said
    if entry_id and not chosen:
        raise not_found()
    left = await photos_left(sessions, photo_limits, reader.id, address)
    if not chosen:
        return Check(photos_left=left)
    if not sarvam.fake:
        limits.take(reader.id, address)
    speaks = Speaks.like(reader, chosen[0])
    known = ideas.find_list(book.title, book.author) or await idea_lists.find(
        sessions, book.catalogue_id
    )
    if known is None:
        # They get a question now. Next time, we may know the book
        writer.ask_for(book.catalogue_id)
    else:
        others = [entry for entry in said if entry not in chosen]
        matches = await match(
            sarvam, [one.what for one in known.ideas], _words(chosen), _notes(others)
        )
        read = [place for place in matches.new if known.ideas[place].percent <= (book.percent or 0)]
        found = _found([one.what for one in known.ideas], matches, read[-MOST_FROM_A_LIST:])
        if found.kind == "ideas":
            return await _in_their_words(sarvam, found, speaks, left)
    return await _ask_them(sarvam, said, entry_id, speaks, left)


async def check_photo(
    sarvam: Sarvam,
    sessions: Sessions,
    limits: PhotoLimits,
    writer: IdeaWriter,
    reader: Reader,
    address: str,
    book_id: UUID,
    photo: bytes,
    language: str | None,
) -> Check:
    """Compare a page with everything they said about the book. The photo is never saved."""
    book, said = await _journal(sessions, reader.id, book_id)
    if not said:
        return Check(photos_left=await photos_left(sessions, limits, reader.id, address))
    picture = await asyncio.to_thread(photos.tidy, photo)
    # Ready-made answers are free, so they never use up a day
    counted: AbstractAsyncContextManager[None] = (
        nullcontext() if sarvam.fake else count_photo(sessions, limits, reader.id, address)
    )
    async with counted:
        page = await sarvam.read_page(picture, language or language_of(book.title))
        left = await photos_left(sessions, limits, reader.id, address)
        if len(on_one_line(page)) < SHORTEST_PAGE:
            raise photos.unreadable()
        on_the_page = await find_ideas(sarvam, page)
        if not on_the_page:
            return Check(photos_left=left)
        if ideas.find_list(book.title, book.author) is None:
            # Only the book. Never the photo, or what is on it
            writer.ask_for(book.catalogue_id)
        matches = await match(sarvam, on_the_page, _all_words(said), "")
        found = _found(on_the_page, matches, matches.new[:MOST_FROM_A_PAGE])
        return await _in_their_words(sarvam, found, Speaks.like(reader, said[0]), left)


async def match(sarvam: Sarvam, known: Sequence[str], words: str, before: str) -> Matches:
    """Which ideas they tell in `words`. `before` is what they said at another time."""

    def ask(question: Question) -> list[Question]:
        return [
            Question(question.ask.format(idea=idea), question.yes, question.no) for idea in known
        ]

    about = "What a reader said about a book, for their own journal:\n"
    both = [*ask(SAID), *ask(OTHER_WAY_ROUND), OWN_VIEW]
    waiting = [sarvam.judge_each("check", about=about + words, questions=both)]
    if before:
        waiting.append(sarvam.judge_each("check", about=about + before, questions=ask(SAID)))
    [*now, own_view], *then = await asyncio.gather(*waiting)
    told, reverse = now[: len(known)], now[len(known) :]
    earlier = then[0] if then else [0.0] * len(known)

    theirs = own_view >= MAY_BE_THEIR_VIEW
    other_way = [
        place
        for place in range(len(known))
        # Not if they had it right before
        if not theirs and reverse[place] >= SURE_OF_THE_REVERSE and earlier[place] < SURE
    ]
    needed = SURE_OF_THEIR_VIEW if theirs else SURE
    got = [place for place in range(len(known)) if told[place] >= needed and reverse[place] < MAYBE]
    best = sorted(got, key=told.__getitem__, reverse=True)[:MOST_GOT]
    return Matches(
        got=sorted(best),
        look_again=max(other_way, key=reverse.__getitem__) if other_way else None,
        new=[
            place
            for place in range(len(known))
            if max(told[place], reverse[place], earlier[place]) < MAYBE
        ],
    )


async def find_ideas(sarvam: Sarvam, page: str) -> list[str]:
    """What a page explains, in a few short sentences."""
    answer = await sarvam.ask(
        "page",
        instructions=PAGE_IDEAS,
        text=f"The page:\n\n{page[:MOST_LETTERS]}",
        answer_shape=PageIdeas.model_json_schema(),
        max_tokens=MAX_TOKENS,
    )
    try:
        found = PageIdeas.model_validate_json(answer).ideas
    except ValidationError:
        logger.warning("Sarvam did not say which ideas are on a page")
        return []
    return list(dict.fromkeys(idea for one in found if (idea := on_one_line(one))))[:6]


async def write_question(
    sarvam: Sarvam, notes: Sequence[str], language: str | None
) -> tuple[int, str] | None:
    """A question, and the place of the note it is about."""
    name = LANGUAGES.get(language or "", "the_language_of_the_notes")
    asked = f"question_in_{name}"
    shape = {
        "type": "object",
        "properties": {"note": {"type": "integer"}, asked: {"type": "string"}},
        "required": ["note", asked],
        "additionalProperties": False,
    }
    answer = await sarvam.ask(
        "question",
        instructions=QUESTION,
        text=f"Ask in {name.replace('_', ' ')}. Their notes, the newest first:\n\n"
        + _numbered(notes),
        answer_shape=shape,
        max_tokens=MAX_TOKENS,
    )
    try:
        given = Asked.model_validate_json(answer.replace(f'"{asked}"', '"question"', 1))
    except ValidationError:
        logger.warning("Sarvam did not write a question")
        return None
    question = on_one_line(given.question)
    if (
        not 0 < given.note <= len(notes)
        or not question.endswith("?")
        or len(question) > LONGEST_QUESTION
    ):
        logger.warning("We leave out a question that looks wrong")
        return None
    return given.note - 1, question


class Asked(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: int
    question: str


@dataclass(frozen=True)
class Speaks:
    """The language of an entry, and the letters this reader likes."""

    language: str | None
    script: str | None

    @classmethod
    def like(cls, reader: Reader, entry: Entry) -> "Speaks":
        script = reader.script
        if entry.typed:
            script = letters_for(script, entry.transcript, entry.language)
        return cls(entry.language, script)


async def say(sarvam: Sarvam, texts: Sequence[str], speaks: Speaks) -> list[str]:
    """Our English ideas, in their language. They stay in English if Sarvam gets it wrong."""
    language = LANGUAGES.get(speaks.language or "")
    if not texts or not language or speaks.language == ENGLISH:
        return list(texts)
    # One field for each. As a list, Sarvam gave back only empty texts in Bengali and Malayalam
    names = [f"idea_{number}_in_{language}" for number in range(1, len(texts) + 1)]
    shape = {
        "type": "object",
        "properties": {name: {"type": "string", "minLength": 1} for name in names},
        "required": names,
        "additionalProperties": False,
    }
    for last_try in (False, True):
        try:
            answer = await sarvam.ask(
                "words",
                instructions=WORDS,
                text=f"Say these in {language}:\n\n" + _numbered(texts),
                answer_shape=shape,
                max_tokens=TOKENS_FOR_AN_IDEA * len(texts),
            )
            given = Said.validate_json(answer)
            # It likes to keep the numbers
            said = [NUMBER.sub("", on_one_line(given.get(name, ""))) for name in names]
        except (ApiError, ValidationError):
            said = []
        if said and all(said):
            break
        # Now and then it gets stuck and never ends. The second time is nearly always fine
        if last_try:
            logger.warning("Ideas stay in English, because Sarvam did not translate them")
            return list(texts)
    return await show(sarvam, said, speaks.script)


# What Sarvam answers with, under the names that we gave
Said = TypeAdapter(dict[str, str])


def language_of(title: str) -> str:
    """The language of the page, as well as a title can tell."""
    if found := from_letters(title):
        return found
    if any("DEVANAGARI" in unicodedata.name(letter, "") for letter in title):
        return "hi-IN"
    return ENGLISH


async def _journal(
    sessions: Sessions, reader_id: UUID, book_id: UUID
) -> tuple[SavedBook, Sequence[Entry]]:
    book = await books.find(sessions, reader_id, book_id)
    if book is None:
        raise not_found()
    return book, await entries.find_all(sessions, book_id)


def _found(known: Sequence[str], matches: Matches, also: Sequence[int]) -> Check:
    look_again = None if matches.look_again is None else known[matches.look_again]
    if not matches.got and look_again is None and not also:
        return Check()
    return Check(
        kind="ideas",
        got=[known[place] for place in matches.got],
        look_again=look_again,
        # One thing at a time is enough
        also=[] if look_again else [known[place] for place in also],
    )


async def _in_their_words(sarvam: Sarvam, found: Check, speaks: Speaks, left: int) -> Check:
    again = [found.look_again] if found.look_again else []
    said = await say(sarvam, [*found.got, *again, *found.also], speaks)
    got, rest = said[: len(found.got)], said[len(found.got) :]
    return Check(
        kind=found.kind,
        got=got,
        look_again=rest[0] if again else None,
        also=rest[len(again) :],
        photos_left=left,
    )


async def _ask_them(
    sarvam: Sarvam, said: Sequence[Entry], entry_id: UUID | None, speaks: Speaks, left: int
) -> Check:
    # Better about something from before: they have just told us this one
    before = [entry for entry in said if entry.id != entry_id and entry.takeaways]
    notes = [(entry, note) for entry in before or said for note in entry.takeaways][:MOST_NOTES]
    if not notes:
        return Check(photos_left=left)
    written = await write_question(sarvam, [note for _, note in notes], speaks.language)
    if written is None:
        return Check(photos_left=left)
    place, question = written
    entry, note = notes[place]
    [shown] = await show(sarvam, [question], speaks.script)
    return Check(
        kind="question", question=shown, about=note, about_entry_id=entry.id, photos_left=left
    )


def _words(said: Sequence[Entry]) -> str:
    """All of it for one entry, and only the takeaways for more."""
    return said[0].transcript[:MOST_LETTERS] if len(said) == 1 else _notes(said)


def _all_words(said: Sequence[Entry]) -> str:
    """Their full words, the newest first. A takeaway can leave out just what the page is about."""
    return "\n".join(entry.transcript for entry in said)[:MOST_LETTERS]


def _notes(said: Sequence[Entry]) -> str:
    """The newest first, up to a limit."""
    texts = ["\n".join(entry.takeaways) or entry.transcript for entry in said]
    return "\n".join(texts)[:MOST_LETTERS]


def _numbered(texts: Sequence[str]) -> str:
    return "\n".join(f"{number}. {text}" for number, text in enumerate(texts, 1))
