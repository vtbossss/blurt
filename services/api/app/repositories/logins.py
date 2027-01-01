"""Save which email opens which journal, and open it on another device."""

from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from sqlalchemy import delete, func, or_, select
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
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


@dataclass(frozen=True)
class TwoJournals:
    """Both have something. Nothing has changed."""

    books: int


async def find_address(sessions: Sessions, reader_id: UUID) -> str | None:
    async with sessions() as session:
        return await session.scalar(select(Email.address).where(Email.reader_id == reader_id))


async def open_journal(
    sessions: Sessions, guest_id: UUID, token_hash: str, *, address: str, inbox: str
) -> Opened | TwoJournals | Literal["gone", "other_email"]:
    async with sessions.begin() as session:
        # Nothing new can arrive in the guest's journal until this is over
        guest = select(Reader.id).where(Reader.id == guest_id).with_for_update()
        if await session.scalar(guest) is None:
            return "gone"
        if mine := await session.get(Email, guest_id):
            return Opened(guest_id, mine.address) if mine.inbox == inbox else "other_email"
        # Someone can delete that journal at this moment. Then the email is free again
        owner_id: UUID | None = None
        while owner_id is None:
            new = (
                insert(Email)
                .values(reader_id=guest_id, address=address, inbox=inbox)
                .on_conflict_do_nothing(index_elements=[Email.inbox])
                .returning(Email.reader_id)
            )
            if await session.scalar(new):
                return Opened(guest_id, address)
            # Nobody can delete it from here on
            owner_id = await session.scalar(
                select(Reader.id)
                .join(Email)
                .where(Email.inbox == inbox)
                .with_for_update(read=True, key_share=True, of=Reader)
            )
        if await session.scalar(
            select(or_(*(select(theirs).where(theirs == guest_id).exists() for theirs in THEIRS)))
        ):
            count = select(func.count()).where(Book.reader_id == guest_id)
            return TwoJournals(await session.scalar(count) or 0)
        await session.execute(
            insert(Token)
            .values(token_hash=token_hash, reader_id=owner_id)
            .on_conflict_do_update(
                index_elements=[Token.token_hash], set_={Token.reader_id: owner_id}
            )
        )
        for table in (SpeechUse, RecapUse, PhotoUse):
            await session.execute(delete(table).where(table.who == str(guest_id)))
        await session.execute(delete(Reader).where(Reader.id == guest_id))
        theirs = select(Email.address).where(Email.reader_id == owner_id)
        return Opened(owner_id, (await session.scalars(theirs)).one())
