"""Blurts: short public thoughts about books. Only the newest ones exist, like a moving window."""

import asyncio
import logging
import secrets
from collections import OrderedDict, defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from datetime import datetime
from math import ceil
from time import monotonic
from uuid import UUID

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.clients.sarvam import Sarvam
from app.core import usage
from app.core.errors import ApiError, not_found
from app.repositories import blurts
from app.repositories.blurts import SavedBlurt
from app.repositories.books import SharedBook
from app.repositories.database import Sessions
from app.services import blurt_check, typed
from app.services.blurt_names import HOW_MANY, name_and_picture
from app.services.book_search import same_author, title_key
from app.services.limits import BlurtLimits

KEEP = 200
# In one answer
PAGE = 50
# How long an open app waits before it asks again. Longer when many people have it open, so that
# together they never ask much more often than this
ASK_AGAIN_SECONDS = 10
LONGEST_WAIT = 60
LOOKS_A_SECOND = 300
# How many we remember that are gone, to tell the apps. Someone who missed more starts again
REMEMBER_GONE = 1000
# How often we look if one of us removed or kept a reported one. It is a command of its own, and
# cannot tell the backend
REFRESH_SECONDS = 5.0
# From different people
ENOUGH_REPORTS = 3
# With fewer people in the window, a few friends could decide what everyone sees as trending
PEOPLE_TO_TREND = 10
# How many different ones must have felt a blurt, or talk about a book
ENOUGH_PEOPLE = 3
MOST_TRENDING = 5

logger = logging.getLogger(__name__)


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
class TrendingBook:
    book: SharedBook
    people: int


@dataclass(frozen=True)
class Trending:
    blurts: list[SeenBlurt]
    books: list[TrendingBook]


@dataclass(frozen=True)
class View:
    blurts: list[SeenBlurt]
    gone: list[UUID]
    newest: str
    trending: Trending | None
    ask_again_in: int
    start_again: bool = False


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
        # Who felt each one too
        self._felt: defaultdict[UUID, set[UUID]] = defaultdict(set)
        # What most people felt and talk about, the most first. Counted again only after a change
        self._most_felt: list[SavedBlurt] = []
        self._most_talked_about: list[TrendingBook] = []
        self._enough_people = False
        self._counted_at = -1
        # What each reader does not want to see again
        self._reported: defaultdict[UUID, set[UUID]] = defaultdict(set)
        self._hidden_people: defaultdict[UUID, set[UUID]] = defaultdict(set)
        self._ask_again_in = ASK_AGAIN_SECONDS
        self._looks = 0
        self._looks_since = monotonic()
        self._loaded = False
        self._refresh_at = 0.0
        # One change at a time, so that this and Postgres always say the same
        self._lock = asyncio.Lock()

    async def refresh(self) -> None:
        """Before anything else. Nearly always, it does nothing.

        The first time does not happen when the backend starts, because the rest of Blurt must start
        without it.
        """
        if self._loaded:
            if monotonic() < self._refresh_at:
                return
            # Before we wait, so that everyone who asks meanwhile goes on
            self._refresh_at = monotonic() + REFRESH_SECONDS
            self._choose_wait()
        async with self._lock:
            try:
                newest = await blurts.find_newest(self._sessions, at_most=KEEP)
                saved = {blurt.id: blurt for blurt in newest}
                new = saved.keys() - self._blurts.keys()
                felt = await blurts.find_felt(self._sessions, new) if new else []
                if not self._loaded:
                    for reader_id, blurt_id in await blurts.find_reports(self._sessions):
                        self._reported[reader_id].add(blurt_id)
                    for reader_id, person_id in await blurts.find_hidden_people(self._sessions):
                        self._hidden_people[reader_id].add(person_id)
            except SQLAlchemyError:
                if not self._loaded:
                    raise
                logger.warning("Could not bring the blurts up to date", exc_info=True)
                return
            self._loaded = True
            self._bring_up_to_date(saved)
            for blurt_id, who in felt:
                self._felt[blurt_id].add(who)

    def _choose_wait(self) -> None:
        seconds = monotonic() - self._looks_since
        if seconds < 1:
            return
        # Everyone asks once in each wait
        people = self._looks / seconds * self._ask_again_in
        wait = ceil(people / LOOKS_A_SECOND)
        self._ask_again_in = min(max(wait, ASK_AGAIN_SECONDS), LONGEST_WAIT)
        self._looks, self._looks_since = 0, monotonic()

    def _bring_up_to_date(self, saved: dict[UUID, SavedBlurt]) -> None:
        gone = self._blurts.keys() - saved.keys()
        new = saved.keys() - self._blurts.keys()
        if not gone and not new:
            return
        self._change += 1
        self._take_away(gone)
        for blurt_id in new:
            self._changed[blurt_id] = self._change
            # It was hidden, and is back
            self._gone.pop(blurt_id, None)
        self._blurts = OrderedDict(saved)

    def newest(self, reader_id: UUID) -> View:
        return self._view(reader_id, self._seen_by(reader_id)[:PAGE])

    def older(self, reader_id: UUID, before: UUID) -> View:
        """The next ones for someone who scrolls down. None if that was the last one."""
        last = self._blurts.get(before) or self._gone.get(before)
        number = last.number if last else 0
        older = [blurt for blurt in self._seen_by(reader_id) if blurt.number < number]
        return self._view(reader_id, older[:PAGE])

    def since(self, reader_id: UUID, after: str) -> View:
        """Only what changed since then, or the newest ones if we cannot tell."""
        run, _, number = after.partition(".")
        change = int(number) if number.isdecimal() else -1
        if run == self._run and self._forgot_until <= change <= self._change:
            changed = []
            # Nearly always, nothing is new
            if change < self._change:
                changed = [
                    blurt for blurt in self._seen_by(reader_id) if self._changed[blurt.id] > change
                ]
            if len(changed) <= PAGE:
                gone = [blurt_id for blurt_id, one in self._gone.items() if one.change > change]
                return self._view(reader_id, changed, gone=gone)
        return self._view(reader_id, self._seen_by(reader_id)[:PAGE], start_again=True)

    def find_own(self, reader_id: UUID, client_id: str) -> SeenBlurt | None:
        """The one they posted already with this name of the app's own."""
        for blurt in self._blurts.values():
            if (blurt.author_id, blurt.client_id) == (reader_id, client_id):
                return self._seen(blurt, reader_id)
        return None

    async def add(
        self, reader_id: UUID, client_id: str, *, book: SharedBook, text: str, spoiler: bool
    ) -> tuple[SeenBlurt, bool]:
        """Only for one that is checked. Says whether it is new."""
        async with self._lock:
            # Sent twice at the same moment
            if saved := self.find_own(reader_id, client_id):
                return saved, False
            try:
                new = await blurts.add(
                    self._sessions,
                    reader_id,
                    client_id,
                    book=book,
                    text=text,
                    language=typed.from_letters(text),
                    spoiler=spoiler,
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
            return self._seen(new, reader_id), True

    async def remove(self, reader_id: UUID, blurt_id: UUID) -> None:
        async with self._lock:
            if not await blurts.remove(self._sessions, reader_id, blurt_id):
                raise not_found()
            self._change += 1
            self._take_away([blurt_id])

    async def feel(self, reader_id: UUID, blurt_id: UUID, *, too: bool) -> None:
        """Once for each person. Sending it twice changes nothing."""
        async with self._lock:
            blurt = self._blurts.get(blurt_id)
            if blurt is None:
                raise not_found()
            if blurt.author_id == reader_id:
                raise ApiError(422, "invalid_input", "This one is yours.")
            if (reader_id in self._felt.get(blurt_id, set())) == too:
                return
            try:
                await blurts.feel(self._sessions, reader_id, blurt_id, too=too)
            except IntegrityError:
                # One of the two is deleted at the same moment
                raise not_found() from None
            self._change += 1
            self._changed[blurt_id] = self._change
            if too:
                self._felt[blurt_id].add(reader_id)
            else:
                self._felt[blurt_id].discard(reader_id)

    async def report(self, reader_id: UUID, blurt_id: UUID, reason: str) -> None:
        """They do not see it again. After enough reports, nobody does until one of us looked."""
        async with self._lock:
            try:
                answer = await blurts.report(
                    self._sessions, reader_id, blurt_id, reason, enough=ENOUGH_REPORTS
                )
            except IntegrityError:
                # They deleted everything at the same moment
                raise not_found() from None
            match answer:
                case "not_found":
                    raise not_found()
                case "own":
                    raise ApiError(422, "invalid_input", "This one is yours. You can delete it.")
            self._reported[reader_id].add(blurt_id)
            if answer == "hidden" and blurt_id in self._blurts:
                logger.warning(
                    "A blurt is hidden after reports. To look at it: make server-reports"
                )
                self._change += 1
                self._take_away([blurt_id])

    async def hide_person(self, reader_id: UUID, blurt_id: UUID) -> list[UUID]:
        """Everything of the one who wrote this, now and later. Returns what to take off the
        screen."""
        blurt = self._blurts.get(blurt_id)
        if blurt is None:
            raise not_found()
        if blurt.author_id == reader_id:
            raise ApiError(422, "invalid_input", "This one is yours. You can delete it.")
        try:
            await blurts.hide_person(self._sessions, reader_id, blurt.author_id)
        except IntegrityError:
            # One of the two deleted everything at the same moment
            raise not_found() from None
        self._hidden_people[reader_id].add(blurt.author_id)
        return [one.id for one in self._blurts.values() if one.author_id == blurt.author_id]

    async def forget_reader(self, reader_id: UUID) -> None:
        """After they deleted everything. Postgres took their blurts away with them."""
        async with self._lock:
            self._change += 1
            self._take_away([one.id for one in self._blurts.values() if one.author_id == reader_id])
            for blurt_id, people in self._felt.items():
                if reader_id in people:
                    people.discard(reader_id)
                    self._changed[blurt_id] = self._change
            self._reported.pop(reader_id, None)
            self._hidden_people.pop(reader_id, None)

    async def join_reader(self, guest_id: UUID, owner_id: UUID, name: int | None) -> None:
        """After a guest joined their other journal. Postgres has moved everything already."""
        async with self._lock:
            self._change += 1
            for blurt_id, blurt in self._blurts.items():
                if blurt.author_id == guest_id and name is not None:
                    self._blurts[blurt_id] = replace(blurt, author_id=owner_id, author_name=name)
                    self._changed[blurt_id] = self._change
                felt = self._felt.get(blurt_id)
                if felt and guest_id in felt:
                    felt.remove(guest_id)
                    felt.add(owner_id)
                    self._changed[blurt_id] = self._change
                # Nobody feels their own
                if felt and owner_id in felt and self._blurts[blurt_id].author_id == owner_id:
                    felt.remove(owner_id)
                    self._changed[blurt_id] = self._change
            if guest_id in self._reported:
                self._reported[owner_id] |= self._reported.pop(guest_id)
            if owner_id in self._reported:
                # Nor do they report it, so they see it again
                own = {one.id for one in self._blurts.values() if one.author_id == owner_id}
                self._reported[owner_id] -= own
            if guest_id in self._hidden_people:
                self._hidden_people[owner_id] |= self._hidden_people.pop(guest_id)
            for hidden in self._hidden_people.values():
                if guest_id in hidden:
                    hidden.remove(guest_id)
                    hidden.add(owner_id)
            if owner_id in self._hidden_people:
                self._hidden_people[owner_id].discard(owner_id)

    def _seen_by(self, reader_id: UUID) -> list[SavedBlurt]:
        """Newest first, without what they reported or hid."""
        newest = reversed(self._blurts.values())
        return [blurt for blurt in newest if self._is_seen_by(reader_id, blurt)]

    def _is_seen_by(self, reader_id: UUID, blurt: SavedBlurt) -> bool:
        # Not with [], which would remember everyone who ever looks
        return blurt.id not in self._reported.get(
            reader_id, ()
        ) and blurt.author_id not in self._hidden_people.get(reader_id, ())

    def _take_away(self, blurt_ids: Iterable[UUID]) -> None:
        for blurt_id in blurt_ids:
            blurt = self._blurts.pop(blurt_id)
            del self._changed[blurt_id]
            self._felt.pop(blurt_id, None)
            self._gone[blurt_id] = _Gone(blurt.number, self._change)
        while len(self._gone) > REMEMBER_GONE:
            _, oldest = self._gone.popitem(last=False)
            self._forgot_until = oldest.change

    def talked_about(self) -> list[TrendingBook]:
        """Books that enough different people talk about, most people first."""
        self._count()
        return self._most_talked_about

    def _trending(self, reader_id: UUID) -> Trending | None:
        self._count()
        if not self._enough_people:
            return None
        felt = [blurt for blurt in self._most_felt if self._is_seen_by(reader_id, blurt)]
        books = self._most_talked_about[:MOST_TRENDING]
        if not felt and not books:
            return None
        return Trending([self._seen(blurt, reader_id) for blurt in felt[:MOST_TRENDING]], books)

    def _count(self) -> None:
        if self._counted_at == self._change:
            return
        self._counted_at = self._change
        newest = list(reversed(self._blurts.values()))
        self._enough_people = len({blurt.author_id for blurt in newest}) >= PEOPLE_TO_TREND
        # Not the covered ones, or the most people would tap what spoils a story. The newest one
        # is first if two have the same number
        self._most_felt = sorted(
            (
                blurt
                for blurt in newest
                if not blurt.spoiler and len(self._felt.get(blurt.id, ())) >= ENOUGH_PEOPLE
            ),
            key=lambda blurt: len(self._felt[blurt.id]),
            reverse=True,
        )
        self._most_talked_about = _most_talked_about(newest)

    def _seen(self, blurt: SavedBlurt, reader_id: UUID) -> SeenBlurt:
        name, picture = name_and_picture(blurt.author_name)
        felt = self._felt.get(blurt.id, set())
        return SeenBlurt(
            id=blurt.id,
            name=name,
            picture=picture,
            book=blurt.book,
            text=blurt.text,
            language=blurt.language,
            spoiler=blurt.spoiler,
            felt=len(felt),
            felt_by_me=reader_id in felt,
            mine=blurt.author_id == reader_id,
            created_at=blurt.created_at,
        )

    def _view(
        self,
        reader_id: UUID,
        shown: Iterable[SavedBlurt],
        *,
        gone: list[UUID] | None = None,
        start_again: bool = False,
    ) -> View:
        self._looks += 1
        return View(
            blurts=[self._seen(blurt, reader_id) for blurt in shown],
            gone=gone or [],
            newest=f"{self._run}.{self._change}",
            trending=self._trending(reader_id),
            ask_again_in=self._ask_again_in,
            start_again=start_again,
        )


async def post(
    window: Window,
    sarvam: Sarvam,
    sessions: Sessions,
    limits: BlurtLimits,
    reader_id: UUID,
    address: str,
    *,
    client_id: str,
    book: SharedBook,
    text: str,
) -> tuple[SeenBlurt, bool]:
    """Check one, and post it only if everything is fine. Says whether it is new."""
    if saved := window.find_own(reader_id, client_id):
        return saved, False
    book = await blurt_check.find_book(sessions, book)
    blurt_check.refuse_contacts(book, text)
    if sarvam.fake:
        spoiler = await blurt_check.is_spoiler(sarvam, book, text)
        return await window.add(reader_id, client_id, book=book, text=text, spoiler=spoiler)
    limits.take_post(reader_id, address)
    is_new = False
    try:
        spoiler = await blurt_check.is_spoiler(sarvam, book, text)
        posted, is_new = await window.add(
            reader_id, client_id, book=book, text=text, spoiler=spoiler
        )
        return posted, is_new
    finally:
        if not is_new:
            limits.give_back(reader_id, address, check=not usage.current().may_have_paid())


def _most_talked_about(newest: Iterable[SavedBlurt]) -> list[TrendingBook]:
    """Only books from our own list: a title that someone typed must not end up where everyone
    looks."""
    people: list[tuple[SharedBook, set[UUID]]] = []
    by_id: dict[str, tuple[SharedBook, set[UUID]]] = {}
    by_title: defaultdict[str, list[tuple[SharedBook, set[UUID]]]] = defaultdict(list)
    for blurt in newest:
        book = blurt.book
        if book.catalogue_id is None:
            continue
        # The catalogue has some books more than once
        alike = by_title[title_key(book.title)]
        found = by_id.get(book.catalogue_id) or next(
            (one for one in alike if same_author(one[0].author, book.author)), None
        )
        if found is None:
            found = (book, set())
            people.append(found)
            alike.append(found)
        by_id[book.catalogue_id] = found
        found[1].add(blurt.author_id)
    books = [TrendingBook(book, len(authors)) for book, authors in people]
    enough = [one for one in books if one.people >= ENOUGH_PEOPLE]
    return sorted(enough, key=lambda one: one.people, reverse=True)
