"""Keeps the covers that people look at, so the next person sees them at once.

Open Library sends each one through three servers, which takes 3 to 5 seconds. We never collect
covers that nobody asked for, because it does not allow that.
"""

import asyncio
import logging
from collections.abc import Iterable
from pathlib import Path
from time import monotonic

from sqlalchemy.exc import SQLAlchemyError

from app.clients.covers import CoverClient, CoverFailed
from app.clients.open_library import COVER_URL
from app.repositories import books, catalogue
from app.repositories.database import Sessions
from app.schemas.cover import number_in

# One page of a search. More would not be gentle with Open Library
AT_ONCE = 10
# More than this many waiting means that something is wrong, so leave the rest to the phones
MAX_WAITING = 100
# After this long, the phone tries by itself. We go on, for the next person
WAIT_SECONDS = 8.0
# Do not ask again and again for a cover that is not there
TRY_AGAIN_SECONDS = 60 * 60
REMEMBER_AT_MOST = 10_000

logger = logging.getLogger(__name__)


class Covers:
    """We run one backend process, so it knows which covers are on their way."""

    def __init__(self, folder: str, client: CoverClient, sessions: Sessions) -> None:
        # Empty turns it off. Then the phones get their covers from Open Library
        self._folder = Path(folder) if folder else None
        self._client = client
        self._sessions = sessions
        self._few = asyncio.Semaphore(AT_ONCE)
        self._coming: dict[int, asyncio.Task[Path | None]] = {}
        self._failed: dict[int, float] = {}

    async def close(self) -> None:
        for task in self._coming.values():
            task.cancel()
        await asyncio.gather(*self._coming.values(), return_exceptions=True)
        await self._client.close()

    def find(self, number: int) -> Path | None:
        """The cover, if we have it."""
        if self._folder is None:
            return None
        path = self._folder / f"{number}.jpg"
        return path if path.is_file() else None

    async def get(self, number: int) -> Path | None:
        """The cover, or nothing if the phone should get it from Open Library by itself."""
        if found := self.find(number):
            return found
        if self._folder is None:
            return None
        # Only covers of our books, so nobody can fill the disk or use us to reach other pictures
        if number not in self._coming and not await self._is_ours(number):
            return None
        task = self._start(number)
        if task is None:
            return None
        try:
            return await asyncio.wait_for(asyncio.shield(task), WAIT_SECONDS)
        except TimeoutError:
            return None

    def get_ready(self, urls: Iterable[str | None]) -> None:
        """Someone is about to see these, so start now and do not wait for the phone to ask."""
        for url in urls:
            number = number_in(url)
            if number is not None and self.find(number) is None:
                self._start(number)

    def _start(self, number: int) -> asyncio.Task[Path | None] | None:
        if self._folder is None:
            return None
        if number in self._coming:
            return self._coming[number]
        if monotonic() < self._failed.get(number, 0) or len(self._coming) >= MAX_WAITING:
            return None
        task = asyncio.create_task(self._fetch(self._folder, number))
        self._coming[number] = task
        task.add_done_callback(lambda _: self._coming.pop(number, None))
        return task

    async def _fetch(self, folder: Path, number: int) -> Path | None:
        try:
            async with self._few:
                picture = await self._client.get(number)
            return await asyncio.to_thread(_save, folder, number, picture)
        except (CoverFailed, OSError) as error:
            logger.info("No copy of a cover: %s", error)
            if len(self._failed) >= REMEMBER_AT_MOST:
                self._failed.clear()
            self._failed[number] = monotonic() + TRY_AGAIN_SECONDS
            return None

    async def _is_ours(self, number: int) -> bool:
        url = COVER_URL.format(number)
        try:
            return await catalogue.has_cover(self._sessions, url) or await books.has_cover(
                self._sessions, url
            )
        except SQLAlchemyError:
            return False


def _save(folder: Path, number: int, picture: bytes) -> Path:
    """In one step, so nobody ever gets half a picture."""
    path = folder / f"{number}.jpg"
    half = folder / f"{number}.half"
    half.write_bytes(picture)
    half.replace(path)
    return path
