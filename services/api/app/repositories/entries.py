"""Save and find the entries in a book."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy import ColumnElement, case, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import Book, CatalogueBook, Entry, Recap


async def find_by_client_id(sessions: Sessions, book_id: UUID, client_id: str) -> Entry | None:
    query = select(Entry).where(Entry.book_id == book_id, Entry.client_id == client_id)
    async with sessions() as session:
        return await session.scalar(query)


async def add(
    sessions: Sessions,
    book_id: UUID,
    client_id: str,
    *,
    chapter: str,
    page: int | None,
    percent: int | None,
    at_least: int | None,
    event: str | None,
    pages: int | None,
    typed: bool,
    language: str | None,
    transcript: str,
    transcript_shown: str,
    takeaways: list[str],
    mood: str,
    has_idea: bool,
    new_session: bool,
) -> tuple[Entry, bool]:
    """Save an entry, or find the one from the same recording. Says whether it is new.

    `pages` is how many their copy has, if they said it.
    """
    query = (
        insert(Entry)
        .values(
            book_id=book_id,
            client_id=client_id,
            chapter=chapter,
            page=page,
            percent=percent,
            at_least=at_least,
            event=event,
            typed=typed,
            language=language,
            transcript=transcript,
            transcript_shown=transcript_shown,
            takeaways=takeaways,
            mood=mood,
            has_idea=has_idea,
            new_session=new_session,
        )
        .on_conflict_do_nothing(index_elements=[Entry.book_id, Entry.client_id])
        .returning(Entry)
    )
    async with sessions.begin() as session:
        new = await session.scalar(query)
        if new:
            changes: dict[str, Any] = {"last_read_at": new.created_at}
            if pages:
                changes["pages"] = pages
            await session.execute(update(Book).where(Book.id == book_id).values(**changes))
            return new, True
        saved = select(Entry).where(Entry.book_id == book_id, Entry.client_id == client_id)
        return (await session.scalars(saved)).one(), False


async def find_all(sessions: Sessions, book_id: UUID) -> Sequence[Entry]:
    """Newest first."""
    query = select(Entry).where(Entry.book_id == book_id)
    async with sessions() as session:
        return (await session.scalars(query.order_by(Entry.created_at.desc(), Entry.id))).all()


async def find(sessions: Sessions, reader_id: UUID, entry_id: UUID) -> Entry | None:
    """Nothing if it belongs to someone else."""
    async with sessions() as session:
        return await session.scalar(select(Entry).where(*_own(reader_id, entry_id)))


async def change(
    sessions: Sessions, reader_id: UUID, entry_id: UUID, changes: dict[str, Any]
) -> Entry | None:
    """Nothing if it belongs to someone else."""
    more: dict[str, Any] = {"edited_at": func.now()} if "takeaways" in changes else {}
    if changes.get("percent"):
        # A yes to our own number tells us nothing new. If it counted, we would learn from ourselves
        more["event"] = case((Entry.at_least == changes["percent"], None), else_=Entry.event)
    elif "at_least" in changes and not changes.get("page"):
        # They said no, so it was perhaps another event
        more["event"] = None
    query = (
        update(Entry).where(*_own(reader_id, entry_id)).values(**changes, **more).returning(Entry)
    )
    async with sessions.begin() as session:
        entry = await session.scalar(query)
        # The recap never says how far they are, so it stays
        if entry and changes.keys() - {"page", "percent", "at_least"}:
            await session.execute(delete(Recap).where(Recap.book_id == entry.book_id))
        return entry


async def remove(sessions: Sessions, reader_id: UUID, entry_id: UUID) -> bool:
    """Says whether there was one. False if it belongs to someone else."""
    query = delete(Entry).where(*_own(reader_id, entry_id)).returning(Entry)
    async with sessions.begin() as session:
        entry = await session.scalar(query)
        if entry is None:
            return False
        if entry.new_session:
            # The rest of that session must not move into the one before it
            next_one = (
                select(Entry.id)
                .where(Entry.book_id == entry.book_id, Entry.created_at > entry.created_at)
                .order_by(Entry.created_at)
                .limit(1)
                .scalar_subquery()
            )
            await session.execute(
                update(Entry).where(Entry.id == next_one).values(new_session=True)
            )
        # Its words may be in the recap, so that goes too
        await session.execute(delete(Recap).where(Recap.book_id == entry.book_id))
        return True


def _own(reader_id: UUID, entry_id: UUID) -> tuple[ColumnElement[bool], ...]:
    own_books = select(Book.id).where(Book.reader_id == reader_id)
    return Entry.id == entry_id, Entry.book_id.in_(own_books)


async def find_places(sessions: Sessions, event: str) -> Sequence[int]:
    """In how many percent of the book people were when they told this event: one number for each
    person, the lowest first. Only from a page or a share that they gave with that entry. Never who,
    and never what they said.
    """
    pages = func.coalesce(
        Book.pages,
        select(CatalogueBook.pages)
        .where(CatalogueBook.catalogue_id == Book.catalogue_id)
        .scalar_subquery(),
    )
    percent = func.coalesce(Entry.page * 100 // pages, Entry.percent)
    query = (
        select(func.min(percent).label("place"))
        .join(Book, Book.id == Entry.book_id)
        .where(Entry.event == event, percent.between(1, 100))
        .group_by(Book.reader_id)
        .order_by("place")
    )
    async with sessions() as session:
        return (await session.scalars(query)).all()
