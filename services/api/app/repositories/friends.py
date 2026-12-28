"""Save and find friends, and the invites that make them."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.database import Sessions
from app.repositories.readers import hold
from app.repositories.tables import Book, Entry, Friendship, Invite, InviteUse, Profile


@dataclass(frozen=True)
class SharedBook:
    title: str
    author: str
    cover_url: str | None
    catalogue_id: str | None


@dataclass(frozen=True)
class Reading:
    book: SharedBook
    last_read_at: datetime


@dataclass(frozen=True)
class Friend:
    """Only what a friend may see. Anything new here is shown to others."""

    id: UUID
    name: str
    reading: list[Reading]


type Refused = Literal["not_found", "own", "no_name", "too_many"]


async def add_invite(
    sessions: Sessions,
    reader_id: UUID,
    code_hash: str,
    *,
    expires_at: datetime,
    day_began: datetime,
    at_most: int,
) -> bool:
    """False if they have made too many today."""
    async with sessions.begin() as session:
        await hold(session, reader_id)
        mine = Invite.reader_id == reader_id
        # Old ones are only in the way. Those from today still count, also the cancelled ones
        await session.execute(
            delete(Invite).where(
                mine, Invite.expires_at < func.now(), Invite.created_at < day_began
            )
        )
        today = select(func.count()).where(mine, Invite.created_at >= day_began)
        if (await session.scalar(today) or 0) >= at_most:
            return False
        session.add(Invite(reader_id=reader_id, code_hash=code_hash, expires_at=expires_at))
        return True


async def cancel_invites(sessions: Sessions, reader_id: UUID) -> None:
    async with sessions.begin() as session:
        await hold(session, reader_id)
        await _cancel_invites(session, reader_id)


async def find_inviter(
    sessions: Sessions, code_hash: str, reader_id: UUID, *, most_uses: int
) -> str | None:
    """The name of who made it, or nothing if it does not work for this reader."""
    async with sessions() as session:
        invite = await _find_open(session, code_hash)
        if invite is None or not await _has_room(session, invite.id, reader_id, most_uses):
            return None
        return await _name(session, invite.reader_id)


async def accept(
    sessions: Sessions, code_hash: str, reader_id: UUID, *, most_uses: int, most_friends: int
) -> UUID | Refused:
    """Make two people friends of each other. Gives back the new friend, or why not."""
    async with sessions.begin() as session:
        invite = await _find_open(session, code_hash)
        if invite is None:
            return "not_found"
        friend_id = invite.reader_id
        if friend_id == reader_id:
            return "own"
        here = await hold(session, reader_id, friend_id)
        # They may have cancelled it, or left, while we waited
        if len(here) < 2 or await _find_open(session, code_hash) is None:
            return "not_found"
        if not await _has_room(session, invite.id, reader_id, most_uses):
            return "not_found"
        if not await _name(session, reader_id):
            return "no_name"
        both = (reader_id, friend_id)
        known = select(Friendship).where(
            Friendship.reader_id == reader_id, Friendship.friend_id == friend_id
        )
        if await session.scalar(known):
            return friend_id
        count = (
            select(func.count())
            .where(Friendship.reader_id.in_(both))
            .group_by(Friendship.reader_id)
        )
        if any(friends >= most_friends for friends in await session.scalars(count)):
            return "too_many"
        session.add_all(
            Friendship(reader_id=one, friend_id=other) for one, other in (both, both[::-1])
        )
        await session.execute(
            insert(InviteUse)
            .values(invite_id=invite.id, reader_id=reader_id)
            .on_conflict_do_nothing()
        )
        return friend_id


async def find_all(sessions: Sessions, reader_id: UUID, *, most_books: int) -> Sequence[Friend]:
    """Newest first, each with what they read now."""
    friends = (
        select(Friendship.friend_id, func.coalesce(Profile.name, "").label("name"))
        .outerjoin(Profile, Profile.reader_id == Friendship.friend_id)
        .where(Friendship.reader_id == reader_id)
        .order_by(Friendship.created_at.desc(), Friendship.friend_id)
    )
    last_read = func.max(Entry.created_at)
    books = (
        select(
            Book.reader_id,
            Book.title,
            Book.author,
            Book.cover_url,
            Book.catalogue_id,
            func.date_trunc("day", last_read, "UTC").label("last_read_at"),
            func.row_number()
            .over(partition_by=Book.reader_id, order_by=(last_read.desc(), Book.id))
            .label("place"),
        )
        # A book without entries is only on the shelf, so nobody has read it yet
        .join(Entry, Entry.book_id == Book.id)
        .join(Friendship, Friendship.friend_id == Book.reader_id)
        .where(Friendship.reader_id == reader_id, Book.hidden_from_friends.is_(False))
        .group_by(Book.id)
        .subquery()
    )
    async with sessions() as session:
        found = (await session.execute(friends)).all()
        reading: defaultdict[UUID, list[Reading]] = defaultdict(list)
        newest = select(books).where(books.c.place <= most_books).order_by(books.c.place)
        for row in await session.execute(newest):
            book = SharedBook(row.title, row.author, row.cover_url, row.catalogue_id)
            reading[row.reader_id].append(Reading(book, row.last_read_at))
    return [Friend(row.friend_id, row.name, reading[row.friend_id]) for row in found]


async def remove(sessions: Sessions, reader_id: UUID, friend_id: UUID) -> bool:
    """For both at once. Says whether they were friends."""
    async with sessions.begin() as session:
        await hold(session, reader_id, friend_id)
        both = (reader_id, friend_id)
        query = (
            delete(Friendship)
            .where(Friendship.reader_id.in_(both), Friendship.friend_id.in_(both))
            .returning(Friendship.reader_id)
        )
        if not (await session.scalars(query)).all():
            return False
        # So they cannot come back with an old link
        await _cancel_invites(session, reader_id)
        return True


async def _find_open(session: AsyncSession, code_hash: str) -> Invite | None:
    query = select(Invite).where(
        Invite.code_hash == code_hash, Invite.expires_at > func.clock_timestamp()
    )
    return await session.scalar(query.execution_options(populate_existing=True))


async def _has_room(
    session: AsyncSession, invite_id: UUID, reader_id: UUID, most_uses: int
) -> bool:
    """Someone who used it before does not need a new place."""
    query = select(InviteUse.reader_id).where(InviteUse.invite_id == invite_id)
    used_by = (await session.scalars(query)).all()
    return reader_id in used_by or len(used_by) < most_uses


async def _name(session: AsyncSession, reader_id: UUID) -> str:
    return await session.scalar(select(Profile.name).where(Profile.reader_id == reader_id)) or ""


async def _cancel_invites(session: AsyncSession, reader_id: UUID) -> None:
    await session.execute(
        update(Invite)
        .where(Invite.reader_id == reader_id, Invite.expires_at > func.now())
        .values(expires_at=func.now())
    )
