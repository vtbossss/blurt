"""Save and find a reader's books."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import Book


async def add(
    sessions: Sessions,
    reader_id: UUID,
    same_book: str,
    *,
    title: str,
    author: str,
    cover_url: str | None,
    catalogue_id: str | None,
) -> tuple[Book, bool]:
    """Save a book, or find the one this reader already has. Says whether it is new.

    Postgres checks and saves in one step, so two taps at the same moment save one book.
    """
    query = (
        insert(Book)
        .values(
            reader_id=reader_id,
            same_book=same_book,
            title=title,
            author=author,
            cover_url=cover_url,
            catalogue_id=catalogue_id,
        )
        .on_conflict_do_nothing(index_elements=[Book.reader_id, Book.same_book])
        .returning(Book)
    )
    async with sessions.begin() as session:
        new = await session.scalar(query)
        if new:
            return new, True
        saved = select(Book).where(Book.reader_id == reader_id, Book.same_book == same_book)
        return (await session.scalars(saved)).one(), False


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[Book]:
    """Last read first. A book with no entries yet counts from when it was added."""
    query = (
        select(Book)
        .where(Book.reader_id == reader_id)
        .order_by(func.coalesce(Book.last_read_at, Book.created_at).desc(), Book.id)
    )
    async with sessions() as session:
        return (await session.scalars(query)).all()
