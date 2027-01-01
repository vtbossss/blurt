"""Finding a book to add. If it cannot be found, the reader adds it by hand.

We look in our own list first, which takes a few milliseconds. Only without a good match, we ask
Open Library, and keep what it finds for the next person.
"""

import asyncio
import logging
import re
from collections import OrderedDict
from collections.abc import Iterable, Sequence
from math import log
from time import monotonic
from unicodedata import category

from app.clients.open_library import (
    CatalogueBook,
    Gone,
    NobodyWaits,
    OpenLibrary,
    OpenLibraryFailed,
)
from app.core.errors import ApiError
from app.repositories import catalogue, tables
from app.repositories.database import Sessions
from app.schemas.books import MAX_LETTERS
from app.services import book_list
from app.services.words import (
    ALIKE,
    NEARLY_THE_SAME,
    joined,
    likeness,
    plain_words,
    without_article,
)

MAX_MATCHES = 10
# With this many of our own, there is no need to ask Open Library
ENOUGH = 3
# With fewer readers, a book may only have the same mistake in its title, so we also look for one
# that they are more likely to mean
WELL_READ = 50
# For everything we ask Open Library, with its second try. Most take 1 to 3 seconds
WAIT_SECONDS = 5.0
# Open Library refuses anything shorter
MIN_LETTERS = 3
REMEMBER_SECONDS = 60 * 60
REMEMBER_AT_MOST = 1000
# How many of our own we look at, to choose the best ones
LOOK_AT = 200
# A shorter name can be a part of too many others, such as "Lee"
SHORTEST_SAME_AUTHOR = 5

# These mean something special in Open Library's searches, such as "title:" or a "-" before a
# word to leave it out. Readers only mean the words
SPECIAL = re.compile(r'[:"()\[\]{}^~*?\\/!&|]|(?<!\S)[+-]+')

logger = logging.getLogger(__name__)


class BookSearch:
    """Searches our own list, and Open Library.

    What Open Library answered is remembered for an hour, only in memory, and never with who
    searched, because searches can be private. Starting the backend again clears it.
    """

    def __init__(self, open_library: OpenLibrary, sessions: Sessions) -> None:
        self._open_library = open_library
        self._sessions = sessions
        self._remembered: OrderedDict[str, tuple[float, list[CatalogueBook]]] = OrderedDict()

    async def close(self) -> None:
        await self._open_library.close()

    async def search(self, typed: str, gone: Gone | None = None) -> list[CatalogueBook]:
        """The best matches, or none if nobody knows the book.

        People search while they type, and the app hangs up on a search when the next one starts.
        `gone` tells us so. Then we do not ask Open Library, because everyone waits in one line for
        it, and the newest search would be the last one in it.
        """
        words = " ".join(SPECIAL.sub(" ", typed).lower().split())
        if len(words) < MIN_LETTERS:
            return []
        plain = plain_words(typed)
        begin = (
            await catalogue.find_starting(self._sessions, plain, at_most=LOOK_AT) if plain else []
        )
        ours = _best_first(begin, plain)
        starting = _once(_show(book, plain) for book in ours)
        enough = len(starting) >= ENOUGH or any(_is_exact(book.title, plain) for book in starting)
        if enough and max(book.readers for book in starting) >= WELL_READ:
            return starting[:MAX_MATCHES]
        try:
            theirs = [] if enough else await self._ask(words, gone)
        except NobodyWaits:
            return []
        found = _once(await self._all_that_fit(plain, ours, theirs or []))
        if not found and theirs is None:
            raise ApiError(
                503,
                "search_unavailable",
                "The search is slow just now. Try again, or add the book yourself.",
                retry=True,
            )
        return found[:MAX_MATCHES]

    async def _all_that_fit(
        self, plain: str, starting: Sequence[tables.CatalogueBook], theirs: list[CatalogueBook]
    ) -> list[CatalogueBook]:
        """Our own books that start like the typed words or look like them, together with what Open
        Library found.

        Those that fit the typed words come first. Open Library also finds words inside a book, and
        those come last.
        """
        alike = await catalogue.find_alike(self._sessions, plain, at_most=LOOK_AT) if plain else []
        kept = await catalogue.find_by_ids(self._sessions, [book.catalogue_id for book in theirs])
        # Open Library's own order counts if two of them fit the same
        in_order = [kept[book.catalogue_id] for book in theirs if book.catalogue_id in kept]
        begins = {book.catalogue_id for book in starting}
        rows = {book.catalogue_id: book for book in [*in_order, *alike]}
        # If a book has the typed words, they are hardly a mistake. Then "centaurs" is not "central"
        typed = set(plain.split())
        there = bool(starting) or any(typed <= set(book.words.split()) for book in rows.values())
        least = NEARLY_THE_SAME if there else ALIKE
        fits = {number: likeness(plain, book.words, least) for number, book in rows.items()}

        def score(book: tables.CatalogueBook) -> float:
            return fits[book.catalogue_id] + _known(book)

        # The typed words are in these, so they come first. But a book that hardly anyone reads can
        # have the same mistake in its title. Then a far more popular one comes before it
        to_beat = max((1.1 + _known(book) for book in starting), default=0)
        fitting = [book for number, book in rows.items() if fits[number] and number not in begins]
        fitting.sort(key=score, reverse=True)
        likelier = [book for book in fitting if score(book) > to_beat]
        best = [*likelier, *starting, *fitting[len(likelier) :]]
        others = [
            _show(kept[book.catalogue_id], plain) if book.catalogue_id in kept else book
            for book in theirs
            if not fits.get(book.catalogue_id) and book.catalogue_id not in begins
        ]
        return [*(_show(book, plain) for book in best), *others]

    async def _ask(self, words: str, gone: Gone | None) -> list[CatalogueBook] | None:
        """What Open Library has, or nothing if it is slow, down or answers with nonsense."""
        remembered = self._remembered.get(words)
        if remembered and monotonic() < remembered[0]:
            return remembered[1]
        try:
            async with asyncio.timeout(WAIT_SECONDS):
                for way in _ways_to_ask(words):
                    found = await self._open_library.search(way, gone)
                    if _once(found):
                        break
        except TimeoutError:
            logger.warning("Open Library was too slow")
            return None
        except OpenLibraryFailed as error:
            logger.warning("Open Library did not help: %s", error)
            return None
        await book_list.save(self._sessions, found)
        shown = _once(found)
        self._remember(words, shown)
        return shown

    def _remember(self, words: str, found: list[CatalogueBook]) -> None:
        self._remembered[words] = (monotonic() + REMEMBER_SECONDS, found)
        self._remembered.move_to_end(words)
        if len(self._remembered) > REMEMBER_AT_MOST:
            self._remembered.popitem(last=False)


def _ways_to_ask(words: str) -> list[str]:
    """The best one first, because each is a turn that everyone else waits for.

    People search while they type, so the last word may be unfinished, which the star says. Only
    with a star, "sleeping on jupiter*" misses that book, so we ask for the exact word as well.
    """
    *before, last = words.split()
    others = " ".join(before)
    if len(last) < MIN_LETTERS:
        # With a star after "harry p", Open Library needs more than 8 seconds
        return [words, others] if len(others) >= MIN_LETTERS else [words]
    # Letters, with the vowel signs of Indian languages. "1984*" and "catch-22*" find other books
    if not all(category(letter)[0] in "LM" for letter in last):
        return [words]
    if others:
        return [f"{others} ({last} OR {last}*)"]
    # Many books have a word that starts like this one, so it can take long
    return [last, f"{last}*"] if len(last) > MIN_LETTERS else [last]


def _is_exact(title: str, plain: str) -> bool:
    return without_article(plain_words(title)) == without_article(plain)


def _best_first(books: Sequence[tables.CatalogueBook], plain: str) -> list[tables.CatalogueBook]:
    def fits(book: tables.CatalogueBook) -> float:
        # Someone who types "har" wants Harry Potter, and not a book that is called "Har"
        return log(book.readers + 1) + 3 * max(_starts(title, plain) for title in book.title_words)

    return sorted(books, key=fits, reverse=True)


def _known(book: tables.CatalogueBook) -> float:
    """Ten times more readers count as much as one letter in ten."""
    return log(book.readers + 1) / 25


def _starts(title: str, plain: str) -> int:
    """2 for exactly this title, and 1 if it only starts like it."""
    title, plain = without_article(title), without_article(plain)
    return (title == plain) + (title.startswith(plain) or title.replace(" ", "").startswith(plain))


def _show(book: tables.CatalogueBook, plain: str) -> CatalogueBook:
    """With the title that fits what they typed, so nobody has to know "O Alquimista"."""
    titles = [book.title, *book.other_titles]
    # The first one wins if two of them fit the same
    title = max(titles, key=lambda one: _title_fits(plain_words(one), plain))
    return CatalogueBook(
        title=title,
        author=book.author,
        cover_url=book.cover_url,
        catalogue_id=book.catalogue_id,
        editions=book.editions,
        readers=book.readers,
    )


def _title_fits(title: str, plain: str) -> float:
    typed, there = set(plain.split()), title.split()
    begins = sum(any(word.startswith(one) for word in there) for one in typed)
    return _starts(title, plain) + begins / max(len(typed), 1) + likeness(plain, title)


def _once(books: Iterable[CatalogueBook]) -> list[CatalogueBook]:
    """Leave out books that cannot be added, and show each book once, in its best copy."""
    by_title: dict[str, list[int]] = {}
    kept: list[CatalogueBook] = []
    for book in books:
        if book.author is None or max(len(book.title), len(book.author)) > MAX_LETTERS:
            continue
        places = by_title.setdefault(title_key(book.title), [])
        same = next((n for n in places if same_author(book.author, kept[n].author)), None)
        if same is None:
            places.append(len(kept))
            kept.append(book)
        elif _quality(book) > _quality(kept[same]):
            # Replacing a copy keeps its place in the list
            kept[same] = book
    return kept


def title_key(title: str) -> str:
    """Equal for two copies of one book."""
    return joined(without_article(plain_words(title)))


def same_author(one: str, other: str | None) -> bool:
    """Also "Premchand" and "Munshi Premchand", or "HADFIELD" and "Chris Hadfield"."""
    shorter, longer = sorted((joined(one), joined(other or "")), key=len)
    if shorter == longer:
        return True
    return len(shorter) >= SHORTEST_SAME_AUTHOR and shorter in longer


def _quality(book: CatalogueBook) -> tuple[bool, int, int]:
    return book.cover_url is not None, book.readers, book.editions
