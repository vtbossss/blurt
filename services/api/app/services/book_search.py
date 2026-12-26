"""Finding a book to add. If it cannot be found, the reader adds it by hand."""

import asyncio
import logging
import re
import unicodedata
from collections import OrderedDict
from time import monotonic

from app.clients.open_library import CatalogueBook, OpenLibrary, OpenLibraryFailed
from app.schemas.books import MAX_LETTERS

MAX_MATCHES = 10
# For the whole search, with its second try. Most take 1 to 3 seconds
WAIT_SECONDS = 5.0
# Open Library refuses anything shorter
MIN_LETTERS = 3
REMEMBER_SECONDS = 60 * 60
REMEMBER_AT_MOST = 1000

# These mean something special in Open Library's searches, such as "title:" or a "-" before a
# word to leave it out. Readers only mean the words
SPECIAL = re.compile(r'[:"()\[\]{}^~*?\\/!&|]|(?<!\S)[+-]+')
# Accents on English letters. Indian vowel signs are other characters, and must stay
ACCENTS = re.compile("[\u0300-\u036f]")

logger = logging.getLogger(__name__)


class BookSearch:
    """Searches Open Library, and remembers the answers for an hour.

    Only in memory, and never with who searched, because searches can be private. Starting the
    backend again clears it.
    """

    def __init__(self, open_library: OpenLibrary) -> None:
        self._open_library = open_library
        self._remembered: OrderedDict[str, tuple[float, list[CatalogueBook]]] = OrderedDict()

    async def close(self) -> None:
        await self._open_library.close()

    async def search(self, typed: str) -> list[CatalogueBook]:
        """The best matches, or none if Open Library is slow, down or answers with nonsense."""
        words = " ".join(SPECIAL.sub(" ", typed).lower().split())
        if len(words) < MIN_LETTERS:
            return []
        remembered = self._remembered.get(words)
        if remembered and monotonic() < remembered[0]:
            return remembered[1]
        try:
            async with asyncio.timeout(WAIT_SECONDS):
                found = _tidy(await self._open_library.search(words))
                if not found:
                    # People search while they type, so the last word may be unfinished
                    found = _tidy(await self._open_library.search(f"{words}*"))
        except TimeoutError:
            logger.warning("Open Library was too slow")
            return []
        except OpenLibraryFailed as error:
            logger.warning("Open Library did not help: %s", error)
            return []
        self._remember(words, found)
        return found

    def _remember(self, words: str, found: list[CatalogueBook]) -> None:
        self._remembered[words] = (monotonic() + REMEMBER_SECONDS, found)
        self._remembered.move_to_end(words)
        if len(self._remembered) > REMEMBER_AT_MOST:
            self._remembered.popitem(last=False)


def _tidy(found: list[CatalogueBook]) -> list[CatalogueBook]:
    """Leave out books that cannot be added, and show each book once, in its best copy."""
    best: dict[tuple[str, str], CatalogueBook] = {}
    for book in found:
        if book.author is None or max(len(book.title), len(book.author)) > MAX_LETTERS:
            continue
        same = (_plain(book.title), _plain(book.author))
        # Replacing a copy keeps its place in the list
        if same not in best or _quality(book) > _quality(best[same]):
            best[same] = book
    return list(best.values())[:MAX_MATCHES]


def _quality(book: CatalogueBook) -> tuple[bool, int]:
    return book.cover_url is not None, book.editions


def _plain(text: str) -> str:
    """Only what matters when comparing, so "Godāna." and "godana" are the same."""
    letters = ACCENTS.sub("", unicodedata.normalize("NFKD", text)).casefold()
    return "".join(letter for letter in letters if unicodedata.category(letter)[0] in "LMN")
