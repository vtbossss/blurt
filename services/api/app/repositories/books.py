"""Save and find a reader's books."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ScalarSelect, Select, case, exists, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import InstrumentedAttribute, aliased

from app.repositories.database import Sessions
from app.repositories.tables import Book, CatalogueBook, Entry


@dataclass(frozen=True)
class SavedBook:
    """A book, with what its entries say about it."""

    id: UUID
    title: str
    author: str
    cover_url: str | None
    catalogue_id: str | None
    last_read_at: datetime | None
    last_chapter: str | None
    percent: int | None
    at_least: int | None
    page: int | None
    pages: int | None
    entry_count: int
    hidden_from_friends: bool


@dataclass(frozen=True)
class SharedBook:
    """A book, as others see it."""

    title: str
    author: str
    cover_url: str | None
    catalogue_id: str | None


async def has_cover(sessions: Sessions, url: str) -> bool:
    """If anyone has a book with this cover."""
    async with sessions() as session:
        return bool(await session.scalar(select(exists().where(Book.cover_url == url))))


async def add(
    sessions: Sessions,
    reader_id: UUID,
    same_book: str,
    *,
    title: str,
    author: str,
    cover_url: str | None,
    catalogue_id: str | None,
    at_most: int,
) -> tuple[SavedBook, bool] | None:
    """Save a book, or find the one this reader already has. Says whether it is new. Nothing if they
    have too many.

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
        .returning(Book.id)
    )
    async with sessions() as session:
        new = await session.scalar(query)
        count = select(func.count()).select_from(Book).where(Book.reader_id == reader_id)
        if new and (await session.scalar(count) or 0) > at_most:
            # Leaving without a commit takes the book away again
            return None
        saved = await session.execute(_books(reader_id).where(Book.same_book == same_book))
        book = SavedBook(**saved.one()._mapping)
        await session.commit()
        return book, new is not None


async def find(sessions: Sessions, reader_id: UUID, book_id: UUID) -> SavedBook | None:
    """Nothing if it belongs to someone else."""
    async with sessions() as session:
        row = (await session.execute(_books(reader_id).where(Book.id == book_id))).one_or_none()
    return SavedBook(**row._mapping) if row else None


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[SavedBook]:
    """Last read first. A book with no entries yet counts from when it was added."""
    query = _books(reader_id).order_by(
        func.coalesce(Book.last_read_at, Book.created_at).desc(), Book.id
    )
    async with sessions() as session:
        return [SavedBook(**row._mapping) for row in await session.execute(query)]


async def change(
    sessions: Sessions, reader_id: UUID, book_id: UUID, changes: dict[str, Any]
) -> SavedBook | None:
    """Nothing if it belongs to someone else."""
    query = update(Book).where(Book.id == book_id, Book.reader_id == reader_id).values(**changes)
    async with sessions.begin() as session:
        await session.execute(query)
        row = (await session.execute(_books(reader_id).where(Book.id == book_id))).one_or_none()
        return SavedBook(**row._mapping) if row else None


def _books(reader_id: UUID) -> Select[*tuple[Any, ...]]:
    last_chapter = (
        select(Entry.chapter)
        .where(Entry.book_id == Book.id, Entry.chapter != "")
        .order_by(Entry.created_at.desc(), Entry.id)
        .limit(1)
        .scalar_subquery()
    )
    page, said, when = _newest(Entry.page), _newest(Entry.percent), _newest(Entry.created_at)
    known = (
        select(CatalogueBook.pages)
        .where(CatalogueBook.catalogue_id == Book.catalogue_id)
        .scalar_subquery()
    )
    # Someone on page 340 of 322 has another edition, so our number is wrong for them
    pages = func.coalesce(Book.pages, case((func.coalesce(page, 0) <= known, known)))
    percent = case(
        (page.is_not(None), func.least(100, func.greatest(1, page * 100 // pages))), else_=said
    )
    # Only from after they last said it themselves. Someone can start a book again
    later = aliased(Entry)
    at_least = (
        select(func.max(later.at_least))
        .where(later.book_id == Book.id, or_(when.is_(None), later.created_at > when))
        .scalar_subquery()
    )
    entry_count = select(func.count()).where(Entry.book_id == Book.id).scalar_subquery()
    return select(
        Book.id,
        Book.title,
        Book.author,
        Book.cover_url,
        Book.catalogue_id,
        Book.last_read_at,
        last_chapter.label("last_chapter"),
        percent.label("percent"),
        case((at_least > func.coalesce(percent, 0), at_least)).label("at_least"),
        page.label("page"),
        pages.label("pages"),
        entry_count.label("entry_count"),
        Book.hidden_from_friends,
    ).where(Book.reader_id == reader_id)


def _newest[T](value: InstrumentedAttribute[T]) -> ScalarSelect[T]:
    """From the newest entry that says how far they are, so its page and percent belong together."""
    return (
        select(value)
        .where(Entry.book_id == Book.id, or_(Entry.page.is_not(None), Entry.percent.is_not(None)))
        .order_by(Entry.created_at.desc(), Entry.id)
        .limit(1)
        .scalar_subquery()
    )
