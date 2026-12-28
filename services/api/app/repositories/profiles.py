"""Save and find what readers say about themselves."""

from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import Profile


async def find(sessions: Sessions, reader_id: UUID) -> Profile | None:
    async with sessions() as session:
        return await session.scalar(select(Profile).where(Profile.reader_id == reader_id))


async def change(sessions: Sessions, reader_id: UUID, changes: dict[str, Any]) -> Profile:
    """Save only what is in `changes`. The first change makes the row."""
    query = (
        insert(Profile)
        .values(reader_id=reader_id, **changes)
        .on_conflict_do_update(index_elements=[Profile.reader_id], set_=changes)
        .returning(Profile)
    )
    async with sessions.begin() as session:
        return (await session.scalars(query)).one()
