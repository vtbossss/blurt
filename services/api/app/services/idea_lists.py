"""Lists of ideas that write themselves, for books that we have no list for.

After someone used the question or the photo for such a book, we look for a public page about it.
Sarvam 105B writes the ideas only from that page, because it makes things up about books. Prism then
takes out what the page does not say. It knows only the book, and never who asked or what they said.
"""

import asyncio
import logging
import re
from collections.abc import Coroutine
from datetime import date
from pathlib import Path
from time import perf_counter
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.clients.sarvam import Question, Sarvam, unavailable
from app.clients.wikipedia import Page, Wikipedia, WikipediaFailed
from app.core import usage
from app.core.errors import ApiError
from app.repositories import book_ideas, catalogue
from app.repositories.database import Sessions
from app.schemas.text import on_one_line
from app.services import usage as usage_rows
from app.services.book_search import title_key
from app.services.ideas import Idea, IdeaList
from app.services.limits import day_began, today
from app.services.words import joined, plain_words

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "book_ideas.md").read_text()
MAX_TOKENS = 1024
MOST_LETTERS = 12_000
FEWEST_IDEAS, MOST_IDEAS = 3, 8
SHORTEST_IDEA, LONGEST_IDEA = 12, 130
# How sure Prism must be that the page says it. Real ones got 0.9 or more
SURE = 0.85
# A public page does not say where in the book an idea comes. So "the book also says" waits until
# they have finished it
AT_THE_END = 100
# What others think of a book. Without cutting it out, Sarvam took the doubts of critics for ideas
# of the book, and Prism agreed, because the page did say them
NOT_THE_BOOK = re.compile(
    r"reception|criticis|critical (?:recep|resp|rev|ana)|critique|^respon(?:se|ses)$|^reviews?\b"
    r"|^prais|controvers|award|\bsales\b|commercial|bestsell|^legacy|^influence|^impact|publication"
    r"|publish|editions?\b|^histor(?:y|ical (?:context|back))|background|^about the author"
    r"|^(?:the )?authors?$|biograph|adaptation|^film|popular culture|translation|^see also|^notes?$"
    r"|^references|^citations|^sources?$|bibliograph|further reading|external|^similar|^works",
    re.IGNORECASE,
)
SAYS = Question(
    'Does the page say that the book itself makes this point: "{idea}"?',
    "The page clearly says that the book teaches or argues this.",
    "The page does not say it, only says something near it, or it is what someone else thinks "
    "about the book.",
)

logger = logging.getLogger(__name__)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: Literal["teaches", "story", "careful", "other"]
    ideas: list[str]


async def find(sessions: Sessions, catalogue_id: str | None) -> IdeaList | None:
    """The list that wrote itself, if there is one with ideas."""
    saved = await book_ideas.find(sessions, catalogue_id) if catalogue_id else None
    if saved is None or not saved.ideas:
        return None
    return IdeaList((), tuple(Idea(AT_THE_END, what) for what in saved.ideas))


class IdeaWriter:
    """Writes one list at a time, in the background. Nobody waits for it, and nobody notices if it
    fails."""

    def __init__(
        self, sarvam: Sarvam, wikipedia: Wikipedia, sessions: Sessions, *, each_day: int
    ) -> None:
        self._sarvam = sarvam
        self._wikipedia = wikipedia
        self._sessions = sessions
        self._each_day = each_day
        self._turn = asyncio.Lock()
        # Only until they are done, so Python does not throw them away
        self._working: set[asyncio.Task[None]] = set()
        # Also those that failed, so a broken day does not cost more than a good one
        self._day = today()
        self._tried: set[str] = set()

    def ask_for(self, catalogue_id: str | None) -> None:
        """Someone used the question or the photo for this book.

        Without a catalogue ID, someone typed the title by hand, so it can be private.
        """
        self._start_day(today())
        if not catalogue_id or catalogue_id in self._tried or len(self._tried) >= self._each_day:
            return
        self._tried.add(catalogue_id)
        self._start(self._work(catalogue_id))

    async def finish(self) -> None:
        """Wait for the ones that began."""
        await asyncio.gather(*self._working)

    async def close(self) -> None:
        for task in self._working:
            task.cancel()
        await asyncio.gather(*self._working, return_exceptions=True)

    def _start(self, work: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(work)
        self._working.add(task)
        task.add_done_callback(self._working.discard)

    def _start_day(self, day: date) -> None:
        if self._day != day:
            self._day = day
            self._tried.clear()

    async def _work(self, catalogue_id: str) -> None:
        async with self._turn:
            # Its own record, because the request that asked for it is over
            used = usage.start()
            began = perf_counter()
            try:
                if await book_ideas.find(self._sessions, catalogue_id):
                    return
                if await book_ideas.count_since(self._sessions, day_began()) >= self._each_day:
                    return
                # Our own title. The one on a reader's shelf can be anything
                known = await catalogue.find_by_ids(self._sessions, [catalogue_id])
                if catalogue_id not in known:
                    return
                book = known[catalogue_id]
                titles = [book.title, *book.other_titles]
                page = await find_page(self._wikipedia, titles, book.author)
                ideas = await write(self._sarvam, book.title, page) if page else []
                await book_ideas.save(
                    self._sessions, catalogue_id, page.title if page else None, ideas
                )
            except (ApiError, WikipediaFailed, SQLAlchemyError) as error:
                logger.warning("Could not write a list of ideas: %s", type(error).__name__)
            except Exception:
                logger.exception("Writing a list of ideas broke")
            finally:
                if used.calls:
                    await usage_rows.save_calls(self._sessions, used)
                logger.info("A list of ideas took %.1f seconds", perf_counter() - began)


async def find_page(wikipedia: Wikipedia, titles: list[str], author: str) -> Page | None:
    """A page that is surely about this book: its title matches, and it names the author."""
    keys = {title_key(title.partition(":")[0]) for title in titles}
    surname = plain_words(author).split()[-1:]
    for title in await wikipedia.find_titles(f"{titles[0]} {author} book"):
        # "Mastery (book)" and "Sapiens: A Brief History of Humankind"
        name = re.sub(r"\s*\([^)]*\)$", "", title).partition(":")[0]
        if title_key(name) not in keys:
            continue
        page = await wikipedia.read(title)
        if page and surname and surname[0] in plain_words(page.sections[0].text).split():
            return page
    return None


def about_the_book(page: Page) -> str:
    """The page without what others think of the book."""
    kept = []
    left_out: int | None = None
    for section in page.sections:
        if left_out is not None and section.level > left_out:
            # Inside a part that we leave out
            continue
        left_out = section.level if NOT_THE_BOOK.search(section.heading) else None
        if left_out is None and section.text:
            kept.append(f"{section.heading}\n{section.text}".strip())
    return "\n\n".join(kept)[:MOST_LETTERS]


async def write(sarvam: Sarvam, title: str, page: Page) -> list[str]:
    """The ideas of a book, or none. Rather none than a wrong one."""
    text = about_the_book(page)
    answer = await sarvam.ask(
        "ideas",
        instructions=INSTRUCTIONS,
        text=f"The book: {on_one_line(title)}\n\nThe page:\n\n{text}",
        answer_shape=Answer.model_json_schema(),
        max_tokens=MAX_TOKENS,
    )
    try:
        written = Answer.model_validate_json(answer)
    except ValidationError:
        # Not the same as no ideas. So we save nothing, and it can try again another day
        logger.warning("Sarvam did not say which ideas a book has")
        raise unavailable() from None
    if written.kind != "teaches":
        return []
    ideas = _tidy(written.ideas, text)
    if len(ideas) < FEWEST_IDEAS:
        return []
    sure = await sarvam.judge_each(
        "ideas",
        about=f"A public page about the book {on_one_line(title)}:\n{text}",
        questions=[Question(SAYS.ask.format(idea=idea), SAYS.yes, SAYS.no) for idea in ideas],
    )
    ideas = [idea for idea, how_sure in zip(ideas, sure, strict=True) if how_sure >= SURE]
    return ideas if len(ideas) >= FEWEST_IDEAS else []


def _tidy(ideas: list[str], page: str) -> list[str]:
    """Short sentences of our own, each only once."""
    on_the_page = joined(page)
    tidy: dict[str, str] = {}
    for one in ideas:
        idea = on_one_line(one).rstrip(".").replace('"', "'")
        key = joined(idea)
        # Never a sentence of the page, and never "The book says that"
        if (
            SHORTEST_IDEA <= len(idea) <= LONGEST_IDEA
            and key not in on_the_page
            and not idea.lower().startswith(("the book", "the author", "this book"))
        ):
            tidy.setdefault(key, idea)
    return list(tidy.values())[:MOST_IDEAS]
