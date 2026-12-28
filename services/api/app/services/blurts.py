"""Blurts: short public thoughts about books. Only the newest ones exist, like a moving window."""

import asyncio
import secrets
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.errors import not_found
from app.repositories import blurts
from app.repositories.blurts import SavedBlurt
from app.repositories.books import SharedBook
from app.repositories.database import Sessions
from app.services import typed
from app.services.blurt_names import HOW_MANY, name_and_picture

KEEP = 200
# In one answer
PAGE = 50
ASK_AGAIN_SECONDS = 10
# How many we remember that are gone, to tell the apps. Someone who missed more starts again
REMEMBER_GONE = 1000


@dataclass(frozen=True)
class SeenBlurt:
    """As one reader sees it. Nothing in it may say who wrote it."""

    id: UUID
    name: str
    picture: str
    book: SharedBook
    text: str
    language: str | None
    spoiler: bool
    felt: int
    felt_by_me: bool
    mine: bool
    created_at: datetime


@dataclass(frozen=True)
class View:
    blurts: list[SeenBlurt]
    gone: list[UUID]
    newest: str
    start_again: bool = False
    trending: None = None
    ask_again_in: int = ASK_AGAIN_SECONDS


@dataclass(frozen=True)
class _Gone:
    number: int
    change: int


class Window:
    """The newest blurts, in memory, because every open app asks for them again and again.

    Postgres has the same ones, so nothing is lost when the backend starts again. We run one backend
    process, so there is only one window. Every change gets the next number, and an app sends the
    last one it knows to get only what came after.
    """

    def __init__(self, sessions: Sessions) -> None:
        self._sessions = sessions
        # After a new start, the numbers begin again. This says that an app has old ones
        self._run = secrets.token_hex(4)
        self._change = 0
        # Oldest first
        self._blurts: OrderedDict[UUID, SavedBlurt] = OrderedDict()
        self._changed: dict[UUID, int] = {}
        self._gone: OrderedDict[UUID, _Gone] = OrderedDict()
        self._forgot_until = 0
        self._loaded = False
        # One change at a time, so that this and Postgres always say the same
        self._lock = asyncio.Lock()

    async def load(self) -> None:
        """Before anything else. Only the first time does something.

        It does not happen when the backend starts, because the rest of Blurt must start without it.
        """
        if self._loaded:
            return
        async with self._lock:
            # Someone else may have done it while we waited
            if not self._loaded:
                for blurt in await blurts.find_newest(self._sessions, at_most=KEEP):
                    self._blurts[blurt.id] = blurt
                    self._changed[blurt.id] = 0
                self._loaded = True

    def newest(self, reader_id: UUID) -> View:
        return self._view(reader_id, list(reversed(self._blurts.values()))[:PAGE])

    def older(self, reader_id: UUID, before: UUID) -> View:
        """The next ones for someone who scrolls down. None if that was the last one."""
        last = self._blurts.get(before) or self._gone.get(before)
        number = last.number if last else 0
        older = [blurt for blurt in reversed(self._blurts.values()) if blurt.number < number]
        return self._view(reader_id, older[:PAGE])

    def since(self, reader_id: UUID, after: str) -> View:
        """Only what changed since then, or the newest ones if we cannot tell."""
        run, _, number = after.partition(".")
        change = int(number) if number.isdecimal() else -1
        if run == self._run and self._forgot_until <= change <= self._change:
            changed = [
                blurt
                for blurt in reversed(self._blurts.values())
                if self._changed[blurt.id] > change
            ]
            if len(changed) <= PAGE:
                gone = [blurt_id for blurt_id, one in self._gone.items() if one.change > change]
                return self._view(reader_id, changed, gone=gone)
        return self._view(reader_id, list(reversed(self._blurts.values()))[:PAGE], start_again=True)

    async def post(
        self, reader_id: UUID, *, client_id: str, book: SharedBook, text: str
    ) -> tuple[SeenBlurt, bool]:
        """Post one, or give back the same one. Says whether it is new."""
        async with self._lock:
            for blurt in self._blurts.values():
                if (blurt.author_id, blurt.client_id) == (reader_id, client_id):
                    return _seen(blurt, reader_id), False
            try:
                new = await blurts.add(
                    self._sessions,
                    reader_id,
                    client_id,
                    book=book,
                    text=text,
                    language=typed.from_letters(text),
                    spoiler=False,
                    names=HOW_MANY,
                    keep=KEEP,
                )
            except IntegrityError:
                # They deleted everything at the same moment
                raise not_found() from None
            self._change += 1
            self._blurts[new.id] = new
            self._changed[new.id] = self._change
            self._take_away(list(self._blurts)[:-KEEP])
            return _seen(new, reader_id), True

    async def remove(self, reader_id: UUID, blurt_id: UUID) -> None:
        async with self._lock:
            if not await blurts.remove(self._sessions, reader_id, blurt_id):
                raise not_found()
            self._change += 1
            self._take_away([blurt_id])

    async def forget_reader(self, reader_id: UUID) -> None:
        """After they deleted everything. Postgres took their blurts away with them."""
        async with self._lock:
            self._change += 1
            self._take_away([one.id for one in self._blurts.values() if one.author_id == reader_id])

    def _take_away(self, blurt_ids: Iterable[UUID]) -> None:
        for blurt_id in blurt_ids:
            blurt = self._blurts.pop(blurt_id)
            del self._changed[blurt_id]
            self._gone[blurt_id] = _Gone(blurt.number, self._change)
        while len(self._gone) > REMEMBER_GONE:
            _, oldest = self._gone.popitem(last=False)
            self._forgot_until = oldest.change

    def _view(
        self,
        reader_id: UUID,
        shown: Iterable[SavedBlurt],
        *,
        gone: list[UUID] | None = None,
        start_again: bool = False,
    ) -> View:
        return View(
            blurts=[_seen(blurt, reader_id) for blurt in shown],
            gone=gone or [],
            newest=f"{self._run}.{self._change}",
            start_again=start_again,
        )


def _seen(blurt: SavedBlurt, reader_id: UUID) -> SeenBlurt:
    name, picture = name_and_picture(blurt.author_name)
    return SeenBlurt(
        id=blurt.id,
        name=name,
        picture=picture,
        book=blurt.book,
        text=blurt.text,
        language=blurt.language,
        spoiler=blurt.spoiler,
        felt=0,
        felt_by_me=False,
        mine=blurt.author_id == reader_id,
        created_at=blurt.created_at,
    )
