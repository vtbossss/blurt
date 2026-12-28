"""Save and find the phrases that readers pin."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import Pin


async def find_by_client_id(sessions: Sessions, reader_id: UUID, client_id: str) -> Pin | None:
    query = select(Pin).where(Pin.reader_id == reader_id, Pin.client_id == client_id)
    async with sessions() as session:
        return await session.scalar(query)


async def add(
    sessions: Sessions,
    reader_id: UUID,
    client_id: str,
    *,
    text: str,
    book_id: UUID | None,
    book_title: str | None,
    book_author: str | None,
    entry_id: UUID | None,
    at_most: int,
) -> tuple[Pin, bool] | None:
    """Save a pin, or find the same one. Says whether it is new. Nothing if they have too many."""
    query = (
        insert(Pin)
        .values(
            reader_id=reader_id,
            client_id=client_id,
            text=text,
            book_id=book_id,
            book_title=book_title,
            book_author=book_author,
            entry_id=entry_id,
        )
        .on_conflict_do_nothing(index_elements=[Pin.reader_id, Pin.client_id])
        .returning(Pin)
    )
    async with sessions() as session:
        new = await session.scalar(query)
        if new is None:
            saved = select(Pin).where(Pin.reader_id == reader_id, Pin.client_id == client_id)
            return (await session.scalars(saved)).one(), False
        count = select(func.count()).select_from(Pin).where(Pin.reader_id == reader_id)
        if (await session.scalar(count) or 0) > at_most:
            # Leaving without a commit takes the pin away again
            return None
        await session.commit()
        return new, True


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[Pin]:
    """Newest first."""
    query = select(Pin).where(Pin.reader_id == reader_id)
    async with sessions() as session:
        return (await session.scalars(query.order_by(Pin.created_at.desc(), Pin.id))).all()


async def change(sessions: Sessions, reader_id: UUID, pin_id: UUID, text: str) -> Pin | None:
    """Nothing if it belongs to someone else."""
    query = (
        update(Pin)
        .where(Pin.id == pin_id, Pin.reader_id == reader_id)
        .values(text=text)
        .returning(Pin)
    )
    async with sessions.begin() as session:
        return await session.scalar(query)


async def remove(sessions: Sessions, reader_id: UUID, pin_id: UUID) -> bool:
    """Says whether there was one. False if it belongs to someone else."""
    query = delete(Pin).where(Pin.id == pin_id, Pin.reader_id == reader_id).returning(Pin.id)
    async with sessions.begin() as session:
        return await session.scalar(query) is not None
