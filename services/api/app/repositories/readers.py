"""Save and find readers."""

from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy import update as sql_update
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import circles
from app.repositories.database import Sessions
from app.repositories.hold import hold
from app.repositories.tables import (
    Friendship,
    Invite,
    InviteUse,
    PhotoUse,
    Reader,
    RecapUse,
    SpeechUse,
    Token,
)


async def add(sessions: Sessions, token_hash: str) -> Reader:
    reader = Reader(token_hash=token_hash)
    async with sessions.begin() as session:
        session.add(reader)
        # Gives them their ID
        await session.flush()
        session.add(Token(token_hash=token_hash, reader_id=reader.id))
    return reader


async def find_by_token_hash(sessions: Sessions, token_hash: str) -> Reader | None:
    """Whose journal this token opens."""
    device = select(Token.reader_id).where(Token.token_hash == token_hash).scalar_subquery()
    # Someone who started while we updated the live server, or after we went back a version, is only
    # in the old column. Copy those before login opens, and then look only in `tokens`
    query = select(Reader).where(or_(Reader.id == device, Reader.token_hash == token_hash))
    async with sessions() as session:
        return await session.scalar(query)


async def update(sessions: Sessions, reader_id: UUID, changes: dict[str, str | None]) -> Reader:
    query = sql_update(Reader).where(Reader.id == reader_id).values(**changes).returning(Reader)
    async with sessions.begin() as session:
        return (await session.scalars(query)).one()


async def remove(sessions: Sessions, reader_id: UUID) -> None:
    """Postgres deletes everything of theirs with them, such as books, entries and pins, and takes
    their ID off the dashboard's rows."""
    async with sessions.begin() as session:
        await hold(session, reader_id, *await _linked(session, reader_id))
        in_circles = [
            circle.id
            for circle in await circles.lock(session, await circles.find_ids(session, reader_id))
        ]
        for table in (SpeechUse, RecapUse, PhotoUse):
            await session.execute(delete(table).where(table.who == str(reader_id)))
        await session.execute(delete(Reader).where(Reader.id == reader_id))
        await circles.delete_empty(session, in_circles)


async def _linked(session: AsyncSession, reader_id: UUID) -> set[UUID]:
    """Friends, and people who used each other's invites. They share rows, so if two of them left at
    the same moment, each would wait for the other."""
    used = select(InviteUse.reader_id, Invite.reader_id.label("maker")).join(
        Invite, Invite.id == InviteUse.invite_id
    )
    links = used.where(or_(InviteUse.reader_id == reader_id, Invite.reader_id == reader_id))
    friends = select(Friendship.friend_id).where(Friendship.reader_id == reader_id)
    linked = {person for row in await session.execute(links) for person in row}
    return linked | set(await session.scalars(friends))
