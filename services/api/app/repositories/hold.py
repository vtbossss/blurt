"""Holding people, so that two changes about them at the same moment wait for each other."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.tables import Reader


async def hold(session: AsyncSession, *reader_ids: UUID) -> set[UUID]:
    """Nobody else can change these people's friends and circles until this is over.

    Returns who still exists.

    Always in the same order, so two people who act at the same moment wait, and never block each
    other. Their journals are not held up.
    """
    query = select(Reader.id).where(Reader.id.in_(reader_ids)).order_by(Reader.id)
    return set(await session.scalars(query.with_for_update(key_share=True)))
