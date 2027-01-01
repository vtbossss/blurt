"""Save which email opens which journal, and open it on another device."""

from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import joining
from app.repositories.database import Sessions
from app.repositories.joining import MovedBook
from app.repositories.tables import (
    BlurtFelt,
    BlurtName,
    BlurtReport,
    Book,
    CircleMember,
    Email,
    Friendship,
    HiddenPerson,
    Invite,
    PhotoUse,
    Pin,
    Reader,
    RecapUse,
    SpeechUse,
    Token,
)

# What a guest would lose if their journal closed
THEIRS = (
    *(Book.reader_id, Pin.reader_id, Friendship.reader_id, CircleMember.reader_id),
    *(Invite.reader_id, BlurtName.reader_id, BlurtFelt.reader_id, BlurtReport.reader_id),
    HiddenPerson.reader_id,
)


@dataclass(frozen=True)
class Opened:
    """This device now opens the journal of the email."""

    reader_id: UUID
    address: str
    moved_books: list[MovedBook] = field(default_factory=list)
    # The number of their made-up name. Empty if they never posted a blurt
    blurt_name: int | None = None


@dataclass(frozen=True)
class TwoJournals:
    """Both have something. Nothing has changed."""

    books: int


async def find_address(sessions: Sessions, reader_id: UUID) -> str | None:
    async with sessions() as session:
        return await session.scalar(select(Email.address).where(Email.reader_id == reader_id))


async def open_journal(
    sessions: Sessions,
    guest_id: UUID,
    token_hash: str,
    *,
    address: str,
    inbox: str,
    join: bool,
) -> Opened | TwoJournals | Literal["gone", "other_email"]:
    """Only with `join`, two journals that both have something become one."""
    while True:
        # Leaving it changes nothing unless the journal is open
        async with sessions.begin() as session:
            owner_id = await session.scalar(select(Email.reader_id).where(Email.inbox == inbox))
            people = {guest_id} if owner_id is None else {guest_id, owner_id}
            # Nothing new can arrive for these two until this is over. In the same order as `hold`
            query = select(Reader.id).where(Reader.id.in_(people)).order_by(Reader.id)
            here = set(await session.scalars(query.with_for_update()))
            if guest_id not in here:
                return "gone"
            if mine := await session.get(Email, guest_id):
                return Opened(guest_id, mine.address) if mine.inbox == inbox else "other_email"
            if owner_id is None:
                new = (
                    insert(Email)
                    .values(reader_id=guest_id, address=address, inbox=inbox)
                    .on_conflict_do_nothing(index_elements=[Email.inbox])
                    .returning(Email.reader_id)
                )
                if await session.scalar(new):
                    return Opened(guest_id, address)
            elif owner := await session.get(Email, owner_id):
                if not join and await _has_something(session, guest_id):
                    count = select(func.count()).where(Book.reader_id == guest_id)
                    return TwoJournals(await session.scalar(count) or 0)
                moved = await joining.join(session, guest_id, owner_id)
                await _move_token(session, token_hash, owner_id)
                await _remove_guest(session, guest_id)
                name = select(BlurtName.number).where(BlurtName.reader_id == owner_id)
                return Opened(owner_id, owner.address, moved, await session.scalar(name))
        # Someone took or deleted that email at this moment, so look again


async def log_out(sessions: Sessions, token_hash: str) -> None:
    """This device opens nothing any more. The journal stays, and so do the others."""
    async with sessions.begin() as session:
        await session.execute(delete(Token).where(Token.token_hash == token_hash))


async def log_out_others(sessions: Sessions, reader_id: UUID, token_hash: str) -> None:
    others = delete(Token).where(Token.reader_id == reader_id, Token.token_hash != token_hash)
    async with sessions.begin() as session:
        await session.execute(others)


async def _has_something(session: AsyncSession, guest_id: UUID) -> bool:
    any_of = (select(theirs).where(theirs == guest_id).exists() for theirs in THEIRS)
    return bool(await session.scalar(select(or_(*any_of))))


async def _move_token(session: AsyncSession, token_hash: str, owner_id: UUID) -> None:
    await session.execute(
        insert(Token)
        .values(token_hash=token_hash, reader_id=owner_id)
        .on_conflict_do_update(index_elements=[Token.token_hash], set_={Token.reader_id: owner_id})
    )


async def _remove_guest(session: AsyncSession, guest_id: UUID) -> None:
    for table in (SpeechUse, RecapUse, PhotoUse):
        await session.execute(delete(table).where(table.who == str(guest_id)))
    await session.execute(delete(Reader).where(Reader.id == guest_id))
