"""Lists of ideas that Sarvam wrote, for books that we have no list for."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import BookIdeas


async def find(sessions: Sessions, catalogue_id: str) -> BookIdeas | None:
    async with sessions() as session:
        return await session.get(BookIdeas, catalogue_id)


async def save(sessions: Sessions, catalogue_id: str, page: str | None, ideas: list[str]) -> None:
    """Also with no ideas, so that we never pay for the same book again."""
    query = insert(BookIdeas).values(catalogue_id=catalogue_id, page=page, ideas=ideas)
    async with sessions.begin() as session:
        await session.execute(query.on_conflict_do_nothing())


async def count_since(sessions: Sessions, moment: datetime) -> int:
    query = select(func.count()).select_from(BookIdeas).where(BookIdeas.created_at >= moment)
    async with sessions() as session:
        return await session.scalar(query) or 0


async def newest(sessions: Sessions, *, at_most: int) -> Sequence[BookIdeas]:
    """Only those with ideas."""
    query = (
        select(BookIdeas)
        .where(func.jsonb_array_length(BookIdeas.ideas) > 0)
        .order_by(BookIdeas.created_at.desc(), BookIdeas.catalogue_id)
    )
    async with sessions() as session:
        return (await session.scalars(query.limit(at_most))).all()


async def empty(sessions: Sessions, catalogue_id: str) -> None:
    """Take the ideas away for everyone. The row stays, so nobody writes them again."""
    async with sessions.begin() as session:
        row = await session.get(BookIdeas, catalogue_id)
        if row:
            row.ideas = []
