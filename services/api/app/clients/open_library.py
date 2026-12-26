"""Every call to Open Library, the free catalogue we search for books.

Its rules are at https://openlibrary.org/developers/api. Searches can be private, so nothing here
logs or repeats what someone searched for.
"""

import asyncio
from dataclasses import dataclass
from time import monotonic

import httpx2
from pydantic import BaseModel, ValidationError

BASE_URL = "https://openlibrary.org"
COVER_URL = "https://covers.openlibrary.org/b/id/{}-M.jpg"
# It asks apps to say who they are. Never put anything about a reader or about us here
HEADERS = {"User-Agent": "Blurt"}
FIELDS = "key,title,author_name,cover_i,edition_count"
# More than we show, because many are the same book again
HOW_MANY = 30
# It allows one search a second from apps that send no email address
SECONDS_BETWEEN = 1.0


class OpenLibraryFailed(Exception):
    """No useful answer. Holds only the kind of problem, never the search."""


@dataclass(frozen=True)
class CatalogueBook:
    title: str
    author: str | None
    cover_url: str | None
    catalogue_id: str
    editions: int


class _Work(BaseModel):
    """One book in its answer. It calls a book with all its editions a work."""

    key: str
    title: str
    author_name: list[str] = []
    cover_i: int | None = None
    edition_count: int = 0


class OpenLibrary:
    def __init__(self, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._http = httpx2.AsyncClient(base_url=BASE_URL, headers=HEADERS, transport=transport)
        self._turn = asyncio.Lock()
        self._next_turn = 0.0

    async def close(self) -> None:
        await self._http.aclose()

    async def search(self, words: str) -> list[CatalogueBook]:
        """Find books, best match first. The caller decides how long to wait."""
        await self._wait_for_turn()
        try:
            response = await self._http.get(
                "/search.json",
                params={"q": words, "fields": FIELDS, "limit": HOW_MANY},
                timeout=None,
            )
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

    async def _wait_for_turn(self) -> None:
        async with self._turn:
            await asyncio.sleep(max(0, self._next_turn - monotonic()))
            self._next_turn = monotonic() + SECONDS_BETWEEN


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
    return CatalogueBook(
        title=title,
        author=next((name for name in authors if name), None),
        cover_url=COVER_URL.format(work.cover_i) if work.cover_i and work.cover_i > 0 else None,
        catalogue_id=work.key,
        editions=work.edition_count,
    )
