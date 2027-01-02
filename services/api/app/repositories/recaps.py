"""Save and find the recaps of a book."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import delete, select

from app.repositories.database import Sessions
from app.repositories.tables import Book, Entry, Recap, RecapFeedback


async def find(
    sessions: Sessions, book_id: UUID, scope: str, first_entry_id: UUID | None = None
) -> Recap | None:
    """`first_entry_id` is where the session begins, for the recap of one session."""
    async with sessions() as session:
        query = select(Recap).where(
            Recap.book_id == book_id,
            Recap.scope == scope,
            Recap.first_entry_id.is_not_distinct_from(first_entry_id),
        )
        return await session.scalar(query)


async def find_owned(sessions: Sessions, reader_id: UUID, recap_id: UUID) -> Recap | None:
    """Nothing if it belongs to someone else."""
    query = (
        select(Recap)
        .join(Book, Book.id == Recap.book_id)
        .where(Recap.id == recap_id, Book.reader_id == reader_id)
    )
    async with sessions() as session:
        return await session.scalar(query)


async def add_feedback(sessions: Sessions, feedback: RecapFeedback) -> None:
    async with sessions.begin() as session:
        session.add(feedback)


async def find_audio(sessions: Sessions, reader_id: UUID, recap_id: UUID) -> bytes | None:
    """Nothing if it belongs to someone else."""
    query = (
        select(Recap.audio)
        .join(Book, Book.id == Recap.book_id)
        .where(Recap.id == recap_id, Book.reader_id == reader_id)
    )
    async with sessions() as session:
        return await session.scalar(query)


async def find_audio_of(sessions: Sessions, recap_id: UUID) -> bytes | None:
    """Only for our own use. It does not check whose it is."""
    async with sessions() as session:
        return await session.scalar(select(Recap.audio).where(Recap.id == recap_id))


async def replace(sessions: Sessions, recap: Recap, made_from: Sequence[Entry]) -> bool:
    """Save a recap in place of the last one of the same kind.

    Saves nothing if an entry it was made from has changed or gone since. The reader may have
    deleted it for a reason, and its words are in this recap. The same if older ones came in from
    another journal, because they would never be told.
    """
    entries = {entry.id: (entry.edited_at, entry.chapter) for entry in made_from}
    async with sessions.begin() as session:
        # First the book and then its entries, like everyone who changes both
        book = select(Book.id).where(Book.id == recap.book_id)
        if await session.scalar(book.with_for_update(read=True, key_share=True)) is None:
            return False
        # Locked until the end, so nobody can delete one just before we save. One that is newer does
        # not matter: the next recap tells it
        newest = max(entry.created_at for entry in made_from)
        query = select(Entry.id, Entry.edited_at, Entry.chapter).where(
            Entry.book_id == recap.book_id, Entry.created_at <= newest
        )
        if recap.first_entry_id:
            # It tells one session, so what they said before that session does not matter either
            query = query.where(Entry.created_at >= min(entry.created_at for entry in made_from))
        rows = await session.execute(query.with_for_update())
        now = {row.id: (row.edited_at, row.chapter) for row in rows}
        if now != entries:
            return False
        await session.execute(
            delete(Recap).where(
                Recap.book_id == recap.book_id,
                Recap.scope == recap.scope,
                Recap.first_entry_id.is_not_distinct_from(recap.first_entry_id),
            )
        )
        session.add(recap)
    return True
