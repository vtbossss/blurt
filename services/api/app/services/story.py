"""How far someone is in a book at least, from what happened in the story.

Sarvam does not know how far into a book something happens, and made that up when we asked. So we
give it a map: the events of the book in order. It only has to say which of them the reader tells.
The maps are in our own words, and their percents are rough, so this is only ever a suggestion.

The percents get better by themselves. If several people told an event and gave their page too, we
know where it is. We only look at those numbers, and never at anyone's words.
"""

import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Question, Sarvam
from app.core.errors import ApiError
from app.services.book_search import same_author, title_key

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "story.md").read_text()
MAX_TOKENS = 30
# On 100 made-up entries, the one wrong event was below this, and 2 of 58 right ones
SURE = 0.5
# Fewer could be one person with several phones, or a mistake
ENOUGH_PEOPLE = 3
YES = "They clearly tell that this event happened in the book."
NO = (
    "They do not tell it, or only hope, fear or guess it, know it from a film, or talk about "
    "something else."
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Event:
    # About how much of the book they have read by then
    percent: int
    what: str
    # The same for everyone who tells it. With the book, because two books can have the same words
    name: str


@dataclass(frozen=True)
class BookMap:
    authors: tuple[str, ...]
    events: tuple[Event, ...]


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: int | None


def _read_maps() -> dict[str, BookMap]:
    """Each under all of its titles."""
    maps = {}
    for book in json.loads((Path(__file__).parent / "book_maps.json").read_text("utf-8")):
        key = title_key(book["titles"][0])
        events = tuple(Event(percent, what, f"{key}: {what}") for percent, what in book["events"])
        for title in book["titles"]:
            maps[title_key(title)] = BookMap(tuple(book["authors"]), events)
    return maps


MAPS = _read_maps()


def find_map(title: str, author: str) -> BookMap | None:
    """Someone who added a book by hand may not know who wrote it. Then the title must do."""
    book = MAPS.get(title_key(title))
    if book and (not author or any(same_author(author, one) for one in book.authors)):
        return book
    return None


async def find(sarvam: Sarvam, title: str, author: str, words: str) -> Event | None:
    """What they told, or nothing. It never fails, because their words matter more.

    Sarvam 105B is good at staying silent, but often names the event next to the right one. Prism
    names the right one, but is not sure enough by itself. So one says if, and the other which.
    """
    book = find_map(title, author)
    if book is None:
        return None
    try:
        if not await _tells_an_event(sarvam, book, words):
            return None
        sure = await sarvam.judge_each(
            "story",
            about=f"What a reader said about a book:\n{words}",
            questions=[
                Question(
                    f'Does the reader say that they have read this part of the book: "{one.what}"?',
                    YES,
                    NO,
                )
                for one in book.events
            ],
        )
    except (ApiError, ValidationError):
        logger.warning("An entry gets no suggestion, because Sarvam did not find an event")
        return None
    best = max(range(len(sure)), key=sure.__getitem__)
    return book.events[best] if sure[best] >= SURE else None


def learned(event: Event, places: Sequence[int]) -> int:
    """Where the event is, from where people were when they told it, the lowest first.

    Someone who tells it can be much further, but never before it. So it is near the lowest one.
    That one can be a mistake, so we leave it out, and a few more if there are many.
    """
    if len(places) < ENOUGH_PEOPLE:
        return event.percent
    return places[max(1, len(places) // 10)]


async def _tells_an_event(sarvam: Sarvam, book: BookMap, words: str) -> bool:
    events = "\n".join(f"{number}. {one.what}" for number, one in enumerate(book.events, 1))
    answer = await sarvam.ask(
        "story",
        instructions=INSTRUCTIONS,
        text=f"Events of the book:\n{events}\n\nWhat they said:\n\n{words}",
        answer_shape=Answer.model_json_schema(),
        max_tokens=MAX_TOKENS,
    )
    number = Answer.model_validate_json(answer).event
    return number is not None and 0 < number <= len(book.events)
