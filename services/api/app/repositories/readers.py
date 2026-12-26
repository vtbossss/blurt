"""Save and find readers."""

from sqlalchemy import select

from app.repositories.database import Sessions
from app.repositories.tables import Reader


async def add(sessions: Sessions, token_hash: str) -> Reader:
    reader = Reader(token_hash=token_hash)
    async with sessions.begin() as session:
        session.add(reader)
    return reader


async def find_by_token_hash(sessions: Sessions, token_hash: str) -> Reader | None:
    async with sessions() as session:
        return await session.scalar(select(Reader).where(Reader.token_hash == token_hash))
