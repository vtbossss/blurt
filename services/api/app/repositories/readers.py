"""Save and find readers."""

from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy import update as sql_update

from app.repositories.database import Sessions
from app.repositories.tables import Reader, RecapUse, SpeechUse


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


async def remove(sessions: Sessions, reader_id: UUID) -> None:
    """Postgres deletes everything of theirs with them, such as books, entries and pins, and takes
    their ID off the dashboard's rows."""
    async with sessions.begin() as session:
        for table in (SpeechUse, RecapUse):
            await session.execute(delete(table).where(table.who == str(reader_id)))
        await session.execute(delete(Reader).where(Reader.id == reader_id))
