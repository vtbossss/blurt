"""Public pages about books, from Wikipedia. It is free.

It gets only the title and the author, from our own list of books. Nothing about a reader.
"""

import asyncio
import re
from dataclasses import dataclass
from time import monotonic

import httpx2
from pydantic import BaseModel, ValidationError

BASE_URL = "https://en.wikipedia.org"
# It asks apps for a name and a version, and refuses a name alone. Never put anything about a reader
# or about us here
HEADERS = {"User-Agent": "Blurt/0.1"}
SECONDS_BETWEEN = 1.0
# If it says "too many requests" without saying for how long
WAIT_SECONDS = 10 * 60
HOW_MANY = 5
TIMEOUT = httpx2.Timeout(15, connect=5)
HEADING = re.compile(r"^(==+)\s*(.+?)\s*==+\s*$", re.MULTILINE)


class WikipediaFailed(Exception):
    """No useful answer. Holds only the kind of problem."""


@dataclass(frozen=True)
class Section:
    # Empty for the start of the page
    heading: str
    # 2 for a main one, and more for those inside it
    level: int
    text: str


@dataclass(frozen=True)
class Page:
    title: str
    sections: tuple[Section, ...]


class _Page(BaseModel):
    title: str
    index: int = 0
    extract: str = ""


class _Query(BaseModel):
    pages: list[_Page] = []


class _Answer(BaseModel):
    # Without a match, it is not there at all
    query: _Query = _Query()


class Wikipedia:
    def __init__(self, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._http = httpx2.AsyncClient(
            base_url=BASE_URL, headers=HEADERS, timeout=TIMEOUT, transport=transport
        )
        self._next_turn = 0.0
        # Until then, it asked us to leave it alone
        self._quiet_until = 0.0

    async def close(self) -> None:
        await self._http.aclose()

    async def find_titles(self, words: str) -> list[str]:
        """Pages that may be about this, best match first."""
        found = await self._get(
            {"generator": "search", "gsrsearch": words, "gsrlimit": HOW_MANY, "prop": "info"}
        )
        return [page.title for page in sorted(found, key=lambda page: page.index)]

    async def read(self, title: str) -> Page | None:
        found = await self._get(
            {"titles": title, "prop": "extracts", "explaintext": 1, "redirects": 1}
        )
        if not found or not found[0].extract:
            return None
        return Page(found[0].title, _sections(found[0].extract))

    async def _get(self, params: dict[str, str | int]) -> list[_Page]:
        if monotonic() < self._quiet_until:
            raise WikipediaFailed("it asked us to wait")
        await asyncio.sleep(max(0, self._next_turn - monotonic()))
        self._next_turn = monotonic() + SECONDS_BETWEEN
        always: dict[str, str | int] = {"action": "query", "format": "json", "formatversion": 2}
        try:
            response = await self._http.get("/w/api.php", params=always | params)
        except httpx2.HTTPError as error:
            raise WikipediaFailed(type(error).__name__) from None
        if response.status_code == 429:
            wait = response.headers.get("retry-after", "")
            self._quiet_until = monotonic() + (int(wait) if wait.isdigit() else WAIT_SECONDS)
        if response.status_code != 200:
            raise WikipediaFailed(f"status {response.status_code}")
        try:
            return _Answer.model_validate_json(response.content).query.pages
        except ValidationError:
            raise WikipediaFailed("an answer in another shape") from None


def _sections(text: str) -> tuple[Section, ...]:
    start, *rest = HEADING.split(text)
    found = [Section("", 1, start.strip())]
    for signs, heading, words in zip(rest[::3], rest[1::3], rest[2::3], strict=True):
        found.append(Section(heading, len(signs), words.strip()))
    return tuple(found)
