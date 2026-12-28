"""Save and find readers."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy import update as sql_update
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.database import Sessions
from app.repositories.tables import Friendship, Reader, RecapUse, SpeechUse


async def add(sessions: Sessions, token_hash: str) -> Reader:
    reader = Reader(token_hash=token_hash)
    async with sessions.begin() as session:
        session.add(reader)
    return reader


async def find_by_token_hash(sessions: Sessions, token_hash: str) -> Reader | None:
    async with sessions() as session:
        return await session.scalar(select(Reader).where(Reader.token_hash == token_hash))


async def update(sessions: Sessions, reader_id: UUID, changes: dict[str, str | None]) -> Reader:
    query = sql_update(Reader).where(Reader.id == reader_id).values(**changes).returning(Reader)
    async with sessions.begin() as session:
        return (await session.scalars(query)).one()


async def hold(session: AsyncSession, *reader_ids: UUID) -> set[UUID]:
    """Nobody else can change these people's friends until this is over. Returns who still exists.

    Always in the same order, so two people who act at the same moment wait, and never block each
    other. Their journals are not held up.
    """
    query = select(Reader.id).where(Reader.id.in_(reader_ids)).order_by(Reader.id)
    return set(await session.scalars(query.with_for_update(key_share=True)))


async def remove(sessions: Sessions, reader_id: UUID) -> None:
    """Postgres deletes everything of theirs with them, such as books, entries and pins, and takes
    their ID off the dashboard's rows."""
    async with sessions.begin() as session:
        friends = select(Friendship.friend_id).where(Friendship.reader_id == reader_id)
        await hold(session, reader_id, *await session.scalars(friends))
        for table in (SpeechUse, RecapUse):
            await session.execute(delete(table).where(table.who == str(reader_id)))
        await session.execute(delete(Reader).where(Reader.id == reader_id))
