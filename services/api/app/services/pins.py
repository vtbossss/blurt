"""Phrases that readers pin to their own page: typed, or from their journal."""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.errors import ApiError, not_found
from app.repositories import books, entries, pins
from app.repositories.database import Sessions
from app.repositories.tables import Pin

# Far more than anyone pins. It only stops strangers from filling our database
MAX_PINS = 1000


async def add(
    sessions: Sessions,
    reader_id: UUID,
    *,
    client_id: str,
    text: str,
    entry_id: UUID | None,
    book_id: UUID | None,
    book_title: str | None,
    book_author: str | None,
) -> tuple[Pin, bool]:
    """Save a pin, or give back the same one. Says whether it is new."""
    saved = await pins.find_by_client_id(sessions, reader_id, client_id)
    if saved:
        return saved, False
    if entry_id:
        entry = await entries.find(sessions, reader_id, entry_id)
        if entry is None or book_id not in (None, entry.book_id):
            raise not_found()
        book_id = entry.book_id
    if book_id:
        book = await books.find(sessions, reader_id, book_id)
        if book is None:
            raise not_found()
        book_title, book_author = book.title, book.author
    try:
        added = await pins.add(
            sessions,
            reader_id,
            client_id,
            text=text,
            book_id=book_id,
            book_title=book_title,
            book_author=book_author,
            entry_id=entry_id,
            at_most=MAX_PINS,
        )
    except IntegrityError:
        # The reader deleted the entry, or everything, at the same moment
        raise not_found() from None
    if added is None:
        raise ApiError(422, "invalid_input", f"You can pin up to {MAX_PINS} phrases.")
    return added


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[Pin]:
    return await pins.find_all(sessions, reader_id)


async def change(sessions: Sessions, reader_id: UUID, pin_id: UUID, text: str) -> Pin:
    pin = await pins.change(sessions, reader_id, pin_id, text)
    if pin is None:
        raise not_found()
    return pin


async def remove(sessions: Sessions, reader_id: UUID, pin_id: UUID) -> None:
    if not await pins.remove(sessions, reader_id, pin_id):
        raise not_found()
