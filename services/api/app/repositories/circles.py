"""Save and find circles, who is in them, and the thoughts they share.

Every change first holds its people, and then the circle, always in this order. So two changes at
the same moment wait for each other, and never block each other.
"""

import hashlib
from collections import defaultdict
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from sqlalchemy import ColumnElement, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.books import SharedBook
from app.repositories.database import Sessions
from app.repositories.hold import hold
from app.repositories.tables import (
    Book,
    Circle,
    CircleMember,
    Entry,
    Friendship,
    Invite,
    Profile,
    Thought,
)

LONGEST_NAME = 40

type SameBook = Callable[[SharedBook, SharedBook], bool]


@dataclass(frozen=True)
class Member:
    id: UUID
    name: str


@dataclass(frozen=True)
class SeenThought:
    """A thought, as one member sees it. Only the author gets the entry it comes from."""

    id: UUID
    author_id: UUID | None
    author_name: str | None
    text: str
    hidden: bool
    entry_id: UUID | None
    created_at: datetime


@dataclass(frozen=True)
class SeenCircle:
    """A circle, as one member sees it. Anything new here is shown to others."""

    id: UUID
    name: str | None
    started_by_me: bool
    book: SharedBook
    members: list[Member]
    seen_at: datetime
    thoughts: list[SeenThought]


@dataclass(frozen=True)
class OwnEntry:
    """An entry of the reader who shares it, with its book."""

    book: SharedBook
    takeaways: list[str]
    transcript_shown: str


@dataclass(frozen=True)
class NewThought:
    entry_id: UUID
    text: str
    hidden: bool


async def find_all(
    sessions: Sessions, reader_id: UUID, *, most_thoughts: int, only: UUID | None = None
) -> list[SeenCircle]:
    """The one with the newest thought first. One without any counts from when it started."""
    mine = (
        select(Circle, CircleMember.seen_at, CircleMember.joined_at)
        .join(CircleMember, CircleMember.circle_id == Circle.id)
        .where(CircleMember.reader_id == reader_id)
    )
    if only:
        mine = mine.where(Circle.id == only)
    async with sessions() as session:
        found = (await session.execute(mine)).all()
        ids = [circle.id for circle, *_ in found]
        everyone: defaultdict[UUID, list[Member]] = defaultdict(list)
        members = (
            select(CircleMember.circle_id, CircleMember.reader_id, _name())
            .outerjoin(Profile, Profile.reader_id == CircleMember.reader_id)
            .where(CircleMember.circle_id.in_(ids))
            .order_by(CircleMember.place)
        )
        for circle_id, member_id, name in await session.execute(members):
            everyone[circle_id].append(Member(member_id, name))
        thoughts = await _find_thoughts(session, reader_id, ids, most_thoughts)
    circles = [
        SeenCircle(
            id=circle.id,
            name=circle.name,
            started_by_me=everyone[circle.id][0].id == reader_id,
            book=_book_of(circle),
            members=[one for one in everyone[circle.id] if one.id != reader_id],
            seen_at=seen_at,
            thoughts=thoughts[circle.id],
        )
        for circle, seen_at, _ in found
        # Everyone left while we looked
        if everyone[circle.id]
    ]
    started = {circle.id: circle.created_at for circle, *_ in found}

    def newest(circle: SeenCircle) -> datetime:
        return circle.thoughts[0].created_at if circle.thoughts else started[circle.id]

    return sorted(circles, key=newest, reverse=True)


async def _find_thoughts(
    session: AsyncSession, reader_id: UUID, circle_ids: list[UUID], most: int
) -> defaultdict[UUID, list[SeenThought]]:
    newest = (
        select(
            Thought.id,
            func.row_number()
            .over(partition_by=Thought.circle_id, order_by=(Thought.created_at.desc(), Thought.id))
            .label("place"),
        )
        .join(
            CircleMember,
            (CircleMember.circle_id == Thought.circle_id) & (CircleMember.reader_id == reader_id),
        )
        # What was shared before someone came was not shared with them
        .where(Thought.circle_id.in_(circle_ids), Thought.created_at >= CircleMember.joined_at)
        .subquery()
    )
    query = (
        select(Thought, _name())
        .join(newest, newest.c.id == Thought.id)
        .outerjoin(Profile, Profile.reader_id == Thought.author_id)
        .where(newest.c.place <= most)
        .order_by(newest.c.place)
    )
    found: defaultdict[UUID, list[SeenThought]] = defaultdict(list)
    for thought, name in await session.execute(query):
        is_mine = thought.author_id == reader_id
        found[thought.circle_id].append(
            SeenThought(
                id=thought.id,
                author_id=None if is_mine else thought.author_id,
                author_name=None if is_mine else name,
                text=thought.text,
                hidden=thought.hidden,
                entry_id=thought.entry_id if is_mine else None,
                created_at=thought.created_at,
            )
        )
    return found


async def start(
    sessions: Sessions,
    reader_id: UUID,
    member_ids: Collection[UUID],
    book: SharedBook,
    name: str | None,
    *,
    is_same: SameBook,
    most_circles: int,
) -> tuple[UUID, bool] | Literal["not_found", "too_many"]:
    """Start a circle, or find the one that the same people have. Says whether it is new."""
    people = {reader_id, *member_ids}
    async with sessions.begin() as session:
        await hold(session, *people)
        known = select(Friendship.friend_id).where(
            Friendship.reader_id == reader_id, Friendship.friend_id.in_(member_ids)
        )
        if set(await session.scalars(known)) != set(member_ids):
            return "not_found"
        for circle in await lock(session, await find_ids(session, reader_id)):
            if is_same(_book_of(circle), book) and await _people_in(session, circle.id) == people:
                return circle.id, False
        if await _anyone_has_too_many(session, people, most_circles):
            return "too_many"
        circle = Circle(
            name=name,
            title=book.title,
            author=book.author,
            cover_url=book.cover_url,
            catalogue_id=book.catalogue_id,
        )
        session.add(circle)
        await session.flush()
        now = datetime.now(UTC)
        session.add_all(
            CircleMember(
                circle_id=circle.id, reader_id=one, place=place, joined_at=now, seen_at=now
            )
            for place, one in enumerate([reader_id, *member_ids])
        )
        return circle.id, True


async def rename(
    sessions: Sessions, reader_id: UUID, circle_id: UUID, name: str
) -> Literal["done", "not_found", "no_name"]:
    async with sessions.begin() as session:
        circle = await _hold_circle(session, reader_id, circle_id)
        if circle is None:
            return "not_found"
        if circle.name is None:
            return "no_name"
        circle.name = name
        return "done"


async def remove_member(
    sessions: Sessions, reader_id: UUID, circle_id: UUID, member_id: UUID
) -> bool:
    """Their thoughts go with them. False if they are not in it, or if it is not this reader's
    to decide."""
    async with sessions.begin() as session:
        if await _hold_circle(session, reader_id, circle_id) is None:
            return False
        is_leaving = member_id == reader_id
        if not is_leaving and await _starter(session, circle_id) != reader_id:
            return False
        gone = await session.scalar(
            delete(CircleMember)
            .where(CircleMember.circle_id == circle_id, CircleMember.reader_id == member_id)
            .returning(CircleMember.reader_id)
        )
        if gone is None:
            return False
        # Someone who was removed must not come back with a link that another member made
        invites = update(Invite).where(
            Invite.circle_id == circle_id, Invite.expires_at > func.now()
        )
        if is_leaving:
            invites = invites.where(Invite.reader_id == reader_id)
        await session.execute(invites.values(expires_at=func.now()))
        await delete_empty(session, [circle_id])
        return True


async def see(sessions: Sessions, reader_id: UUID, circle_id: UUID) -> bool:
    query = (
        update(CircleMember)
        .where(CircleMember.circle_id == circle_id, CircleMember.reader_id == reader_id)
        .values(seen_at=datetime.now(UTC))
        .returning(CircleMember.reader_id)
    )
    async with sessions.begin() as session:
        return await session.scalar(query) is not None


async def find_own_entries(
    sessions: Sessions, reader_id: UUID, entry_ids: Collection[UUID]
) -> dict[UUID, OwnEntry]:
    """Only those that belong to this reader."""
    query = (
        select(Entry, Book)
        .join(Book, Book.id == Entry.book_id)
        .where(Entry.id.in_(entry_ids), Book.reader_id == reader_id)
    )
    async with sessions() as session:
        return {
            entry.id: OwnEntry(_book_of(book), entry.takeaways, entry.transcript_shown)
            for entry, book in await session.execute(query)
        }


async def find_shared(
    sessions: Sessions, reader_id: UUID, circle_id: UUID
) -> set[tuple[UUID, str]]:
    """What this reader has shared there already."""
    query = select(Thought.entry_id, Thought.text).where(
        Thought.circle_id == circle_id, Thought.author_id == reader_id
    )
    async with sessions() as session:
        return {(row.entry_id, row.text) for row in await session.execute(query)}


async def share(
    sessions: Sessions,
    reader_id: UUID,
    circle_id: UUID,
    thoughts: Sequence[NewThought],
    *,
    at_most: int,
) -> Literal["done", "not_found", "too_many"]:
    """All of them or none. One that is already there stays as it is."""
    async with sessions.begin() as session:
        if await _hold_circle(session, reader_id, circle_id) is None:
            return "not_found"
        now = datetime.now(UTC)
        for number, thought in enumerate(thoughts):
            await session.execute(
                insert(Thought)
                .values(
                    circle_id=circle_id,
                    author_id=reader_id,
                    entry_id=thought.entry_id,
                    text=thought.text,
                    same_text=hashlib.sha256(thought.text.encode()).hexdigest(),
                    hidden=thought.hidden,
                    # The first one they picked stays on top
                    created_at=now + timedelta(microseconds=len(thoughts) - number),
                )
                .on_conflict_do_nothing()
            )
        count = select(func.count()).where(
            Thought.circle_id == circle_id, Thought.author_id == reader_id
        )
        if (await session.scalar(count) or 0) > at_most:
            await session.rollback()
            return "too_many"
        return "done"


async def hide(
    sessions: Sessions, reader_id: UUID, circle_id: UUID, thought_id: UUID, hidden: bool
) -> bool:
    """False if someone else shared it."""
    query = (
        update(Thought)
        .where(
            Thought.id == thought_id,
            Thought.circle_id == circle_id,
            Thought.author_id == reader_id,
        )
        .values(hidden=hidden)
        .returning(Thought.id)
    )
    async with sessions.begin() as session:
        return await session.scalar(query) is not None


async def take_back(sessions: Sessions, reader_id: UUID, circle_id: UUID, thought_id: UUID) -> bool:
    """False if someone else shared it."""
    query = (
        delete(Thought)
        .where(
            Thought.id == thought_id,
            Thought.circle_id == circle_id,
            Thought.author_id == reader_id,
        )
        .returning(Thought.id)
    )
    async with sessions.begin() as session:
        return await session.scalar(query) is not None


async def join(
    session: AsyncSession, reader_id: UUID, circle_id: UUID, *, most_people: int, most_circles: int
) -> Literal["done", "full", "too_many"]:
    """Used by an invite, which already holds the circle and its two people."""
    people = await _people_in(session, circle_id)
    if reader_id in people:
        return "done"
    if len(people) >= most_people:
        return "full"
    if await _anyone_has_too_many(session, {reader_id}, most_circles):
        return "too_many"
    last = select(func.max(CircleMember.place)).where(CircleMember.circle_id == circle_id)
    now = datetime.now(UTC)
    session.add(
        CircleMember(
            circle_id=circle_id,
            reader_id=reader_id,
            place=(await session.scalar(last) or 0) + 1,
            joined_at=now,
            seen_at=now,
        )
    )
    circle = await session.get_one(Circle, circle_id)
    if circle.name is None and len(people) >= 2:
        # "You and Asha" does not fit three people
        circle.name = circle.title[:LONGEST_NAME].strip()
    return "done"


async def lock(session: AsyncSession, circle_ids: Collection[UUID]) -> list[Circle]:
    """Nobody else can change these circles until this is over. First hold the people."""
    query = select(Circle).where(Circle.id.in_(circle_ids)).order_by(Circle.id)
    return list(
        await session.scalars(query.with_for_update().execution_options(populate_existing=True))
    )


async def find_ids(session: AsyncSession, reader_id: UUID) -> list[UUID]:
    query = select(CircleMember.circle_id).where(CircleMember.reader_id == reader_id)
    return list(await session.scalars(query))


async def delete_empty(session: AsyncSession, circle_ids: Collection[UUID]) -> None:
    is_empty = ~select(CircleMember).where(CircleMember.circle_id == Circle.id).exists()
    await session.execute(delete(Circle).where(Circle.id.in_(circle_ids), is_empty))


async def delete_pairs(session: AsyncSession, one: UUID, other: UUID) -> None:
    """Every circle of only these two, when they stop being friends."""
    both = set(await find_ids(session, one)) & set(await find_ids(session, other))
    for circle in await lock(session, both):
        if await _people_in(session, circle.id) == {one, other}:
            await session.execute(delete(Circle).where(Circle.id == circle.id))


async def is_member(session: AsyncSession, reader_id: UUID, circle_id: UUID) -> bool:
    return reader_id in await _people_in(session, circle_id)


async def count_people(session: AsyncSession, circle_id: UUID) -> int:
    return len(await _people_in(session, circle_id))


def _name() -> ColumnElement[str]:
    return func.coalesce(Profile.name, "").label("name")


def _book_of(saved: Circle | Book) -> SharedBook:
    return SharedBook(saved.title, saved.author, saved.cover_url, saved.catalogue_id)


async def _hold_circle(session: AsyncSession, reader_id: UUID, circle_id: UUID) -> Circle | None:
    """Nothing if this reader is not in it."""
    await hold(session, reader_id)
    found = await lock(session, [circle_id])
    return found[0] if found and await is_member(session, reader_id, circle_id) else None


async def _people_in(session: AsyncSession, circle_id: UUID) -> set[UUID]:
    query = select(CircleMember.reader_id).where(CircleMember.circle_id == circle_id)
    return set(await session.scalars(query))


async def _starter(session: AsyncSession, circle_id: UUID) -> UUID | None:
    query = (
        select(CircleMember.reader_id)
        .where(CircleMember.circle_id == circle_id)
        .order_by(CircleMember.place)
        .limit(1)
    )
    return await session.scalar(query)


async def _anyone_has_too_many(session: AsyncSession, people: Collection[UUID], most: int) -> bool:
    count = (
        select(func.count())
        .where(CircleMember.reader_id.in_(people))
        .group_by(CircleMember.reader_id)
    )
    return any(circles >= most for circles in await session.scalars(count))
