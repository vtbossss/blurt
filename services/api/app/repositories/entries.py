"""Save and find the entries in a book."""

from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import Book, Entry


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
    language: str | None,
    transcript: str,
    transcript_shown: str,
    takeaways: list[str],
    mood: str,
) -> tuple[Entry, bool]:
    """Save an entry, or find the one from the same recording. Says whether it is new."""
    query = (
        insert(Entry)
        .values(
            book_id=book_id,
            client_id=client_id,
            chapter=chapter,
            language=language,
            transcript=transcript,
            transcript_shown=transcript_shown,
            takeaways=takeaways,
            mood=mood,
        )
        .on_conflict_do_nothing(index_elements=[Entry.book_id, Entry.client_id])
        .returning(Entry)
    )
    async with sessions.begin() as session:
        new = await session.scalar(query)
        if new:
            await session.execute(
                update(Book).where(Book.id == book_id).values(last_read_at=new.created_at)
            )
            return new, True
        saved = select(Entry).where(Entry.book_id == book_id, Entry.client_id == client_id)
        return (await session.scalars(saved)).one(), False
