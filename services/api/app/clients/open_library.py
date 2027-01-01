"""Every call to Open Library, the free catalogue we search for books.

Its rules are at https://openlibrary.org/developers/api. Searches can be private, so nothing here
logs or repeats what someone searched for.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from time import monotonic

import httpx2
from pydantic import BaseModel, ValidationError

BASE_URL = "https://openlibrary.org"
COVER_URL = "https://covers.openlibrary.org/b/id/{}-M.jpg"
# It asks apps to say who they are. Never put anything about a reader here. Our email address is
# only in the settings, because this repo is public
HEADERS = {"User-Agent": "Blurt"}
FIELDS = "key,title,author_name,cover_i,edition_count,readinglog_count,number_of_pages_median"
# Less is a leaflet or a mistake, and nothing has more
FEWEST_PAGES, MOST_PAGES = 10, 20_000
# More than we show, because many are the same book again
HOW_MANY = 30
# The most it gives at once. It takes about 8 seconds
BOOKS_ON_A_PAGE = 1000
# With their other titles. On bigger pages, it leaves most of those out
TRANSLATED_ON_A_PAGE = 250
# It allows one search a second, and three from apps that send an email address
SECONDS_BETWEEN = 1.0
SECONDS_BETWEEN_WITH_EMAIL = 0.35
# Connecting takes half a second, so the next person uses the same connection. Without this, it
# would close after 5 seconds
STAY_CONNECTED_SECONDS = 5 * 60.0

# If the person who searched has stopped waiting
type Gone = Callable[[], Awaitable[bool]]


class OpenLibraryFailed(Exception):
    """No useful answer. Holds only the kind of problem, never the search."""


class NobodyWaits(Exception):
    """The person who searched has gone, so we did not ask."""


@dataclass(frozen=True)
class CatalogueBook:
    title: str
    author: str | None
    cover_url: str | None
    catalogue_id: str
    editions: int
    # How many people there have it on a list
    readers: int = 0
    # What it is called in the language that we asked for, such as "The Alchemist"
    translated: str | None = None
    # The middle one of all editions
    pages: int | None = None


class _Edition(BaseModel):
    title: str = ""


class _Editions(BaseModel):
    docs: list[_Edition] = []


class _Work(BaseModel):
    """One book in its answer. It calls a book with all its editions a work."""

    key: str
    title: str
    author_name: list[str] = []
    cover_i: int | None = None
    edition_count: int = 0
    readinglog_count: int = 0
    # Anything, because a book with an odd number is still a book
    number_of_pages_median: object = None
    editions: _Editions = _Editions()


class OpenLibrary:
    def __init__(
        self, transport: httpx2.AsyncBaseTransport | None = None, *, email: str = ""
    ) -> None:
        self._seconds_between = SECONDS_BETWEEN_WITH_EMAIL if email else SECONDS_BETWEEN
        self._http = httpx2.AsyncClient(
            base_url=BASE_URL,
            headers={"User-Agent": f"Blurt ({email})"} if email else HEADERS,
            limits=httpx2.Limits(keepalive_expiry=STAY_CONNECTED_SECONDS),
            transport=transport,
        )
        self._turn = asyncio.Lock()
        self._next_turn = 0.0

    async def close(self) -> None:
        await self._http.aclose()

    async def search(self, words: str, gone: Gone | None = None) -> list[CatalogueBook]:
        """Find books, best match first. The caller decides how long to wait."""
        return await self._get({"q": words, "fields": FIELDS, "limit": HOW_MANY}, gone)

    async def popular(self, among: str, page: int, *, translated: bool) -> list[CatalogueBook]:
        """Many books at once, the most read first. `among` is in Open Library's own words.

        It lists a book under its first title. With `translated`, we also get the title that people
        here know, but far fewer books at once.
        """
        params: dict[str, str | int] = {"q": among, "sort": "readinglog", "page": page}
        if not translated:
            return await self._get(params | {"fields": FIELDS, "limit": BOOKS_ON_A_PAGE})
        fields = f"{FIELDS},editions,editions.title"
        # English, unless `among` is one language. Then it gives the title in that one
        return await self._get(
            params | {"limit": TRANSLATED_ON_A_PAGE, "lang": "en", "fields": fields}
        )

    async def _get(
        self, params: dict[str, str | int], gone: Gone | None = None
    ) -> list[CatalogueBook]:
        await self._wait_for_turn(gone)
        try:
            response = await self._http.get("/search.json", params=params, timeout=None)
        except httpx2.HTTPError as error:
            raise OpenLibraryFailed(type(error).__name__) from None
        if response.status_code != 200:
            raise OpenLibraryFailed(f"status {response.status_code}")
        try:
            found = response.json()["docs"]
        except (ValueError, KeyError, TypeError):
            found = None
        if not isinstance(found, list):
            raise OpenLibraryFailed("an answer in another shape")
        return [book for item in found if (book := _read(item))]

    async def _wait_for_turn(self, gone: Gone | None) -> None:
        async with self._turn:
            await asyncio.sleep(max(0, self._next_turn - monotonic()))
            # Only now, because most people who go do so while they wait. The next one in the line
            # gets this turn
            if gone and await gone():
                raise NobodyWaits
            self._next_turn = monotonic() + self._seconds_between


def _read(item: object) -> CatalogueBook | None:
    """One book, or nothing if it is incomplete. Anyone can edit Open Library, so some are odd."""
    try:
        work = _Work.model_validate(item)
    except ValidationError:
        return None
    # Titles can have line breaks and double spaces in them
    title = " ".join(work.title.split())
    if not title or not work.key.startswith("/works/"):
        return None
    authors = [" ".join(name.split()) for name in work.author_name]
    translated = next((" ".join(one.title.split()) for one in work.editions.docs), "") or None
    pages = work.number_of_pages_median
    if not isinstance(pages, int) or not FEWEST_PAGES <= pages <= MOST_PAGES:
        pages = None
    return CatalogueBook(
        title=title,
        author=next((name for name in authors if name), None),
        cover_url=COVER_URL.format(work.cover_i) if work.cover_i and work.cover_i > 0 else None,
        catalogue_id=work.key,
        editions=work.edition_count,
        readers=work.readinglog_count,
        translated=translated if translated != title else None,
        pages=pages,
    )
