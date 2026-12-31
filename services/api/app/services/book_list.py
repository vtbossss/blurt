"""Our own list of books. It starts with the popular ones, and grows with each search."""

import asyncio
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import SQLAlchemyError

from app.clients.open_library import CatalogueBook, OpenLibrary, OpenLibraryFailed
from app.repositories import catalogue
from app.repositories.catalogue import NewBook
from app.repositories.database import Sessions
from app.schemas.books import MAX_LETTERS
from app.services.words import joined, plain_words

# About 80 MB. Every daily backup has all of it, and must stay small
MAX_BOOKS = 200_000
# With another name, the live backend gets all of them again right after the next deploy
NAME = "books with 20 readers"


@dataclass(frozen=True)
class Pages:
    among: str
    first: int
    last: int
    # Also what the books are called in English, or in that language. It takes longer
    translated: bool


# The most read ones, with the English title of those that were first written in another language.
# At least 20 people there have each of them on a list: about 69,000
POPULAR = "readinglog_count:[20 TO *]"
INDIAN = ("hin", "ben", "tam", "tel", "mar", "mal", "kan", "guj", "pan", "ori")
WANTED = [
    Pages(POPULAR, 1, 40, translated=True),
    Pages(POPULAR, 11, 69, translated=False),
    *(Pages(f"language:{language}", 1, 4, translated=True) for language in INDIAN),
    *(Pages(f"language:{language}", 2, 2, translated=False) for language in INDIAN),
]
# For one page of up to 1,000 books
WAIT_SECONDS = 90.0
CHECK_EVERY_SECONDS = 60 * 60

logger = logging.getLogger(__name__)


async def save(sessions: Sessions, books: Sequence[CatalogueBook]) -> None:
    """Keep them for everyone. If that fails, the reader still gets their books."""
    new = [
        _new(book, book.author)
        for book in books
        if book.author and max(len(book.title), len(book.author)) <= MAX_LETTERS
    ]
    try:
        await catalogue.save(sessions, new, in_words=_in_words, at_most=MAX_BOOKS)
    except SQLAlchemyError:
        logger.warning("Could not keep the books from a search", exc_info=True)


def _new(book: CatalogueBook, author: str) -> NewBook:
    title, others = book.title, []
    if book.translated and len(book.translated) <= MAX_LETTERS:
        one, other = joined(book.title), joined(book.translated)
        if one not in other and other not in one:
            # "O Alquimista" is "The Alchemist" for people here. But "Twisted Love (Collector's
            # Edition)" is only a longer name
            title, others = book.translated, [book.title]
    return NewBook(
        catalogue_id=book.catalogue_id,
        title=title,
        other_titles=others,
        author=author,
        cover_url=book.cover_url,
        readers=book.readers,
        editions=book.editions,
        pages=book.pages,
    )


def _in_words(book: NewBook) -> tuple[list[str], str]:
    """What we search in, with a space before each word. Each title is also there in one piece, for
    people who type "harrypotter"."""
    titles = [book.title, *book.other_titles]
    pieces = [*map(plain_words, titles), plain_words(book.author), *map(joined, titles)]
    return list(map(plain_words, titles)), f" {' '.join(pieces)} "


async def refresh(
    open_library: OpenLibrary, sessions: Sessions, picked: Sequence[str] = ()
) -> bool:
    """Get the popular books again, and first those that we picked ourselves. It takes about 30
    minutes, and searches go on meanwhile. Says whether it got nearly all of them."""
    ours = " OR ".join(f"key:{catalogue_id}" for catalogue_id in picked)
    all_wanted = [Pages(ours, 1, 1, translated=True), *WANTED] if ours else WANTED
    pages = [(one, page) for one in all_wanted for page in range(one.first, one.last + 1)]
    failed = 0
    for wanted, page in pages:
        try:
            async with asyncio.timeout(WAIT_SECONDS):
                found = await open_library.popular(wanted.among, page, translated=wanted.translated)
        except (OpenLibraryFailed, TimeoutError):
            failed += 1
            continue
        await save(sessions, found)
    logger.info("Refreshed our books: %d of %d pages", len(pages) - failed, len(pages))
    if failed > len(pages) // 10:
        return False
    await catalogue.save_refresh(sessions, NAME)
    return True


async def refresh_when_old(
    open_library: OpenLibrary, sessions: Sessions, days: int, picked: Sequence[str] = ()
) -> None:
    """Runs as long as the backend does. If a refresh fails, it tries again an hour later."""
    while days:
        try:
            last = await catalogue.find_refresh(sessions, NAME)
            if last is None or datetime.now(UTC) - last >= timedelta(days=days):
                await refresh(open_library, sessions, picked)
        except SQLAlchemyError:
            logger.warning("Could not refresh our books", exc_info=True)
        await asyncio.sleep(CHECK_EVERY_SECONDS)
