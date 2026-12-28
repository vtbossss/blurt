"""The books in a reader's journal."""

import hashlib
import unicodedata
from collections.abc import Sequence
from typing import Any
from uuid import UUID

from app.core.errors import ApiError, not_found
from app.repositories import books
from app.repositories.books import SavedBook, SharedBook
from app.repositories.database import Sessions

# Far more than anyone reads. It only stops strangers from filling our database
MAX_BOOKS = 200


async def add(
    sessions: Sessions,
    reader_id: UUID,
    *,
    title: str,
    author: str,
    cover_url: str | None,
    catalogue_id: str | None,
) -> tuple[SavedBook, bool]:
    """Save a book, or give back the same one if this reader has it. Says whether it is new."""
    added = await books.add(
        sessions,
        reader_id,
        _same_book(title, author, catalogue_id),
        title=title,
        author=author,
        cover_url=cover_url,
        catalogue_id=catalogue_id,
        at_most=MAX_BOOKS,
    )
    if added is None:
        raise ApiError(422, "invalid_input", f"You can keep up to {MAX_BOOKS} books in Blurt.")
    return added


async def change(
    sessions: Sessions, reader_id: UUID, book_id: UUID, changes: dict[str, Any]
) -> SavedBook:
    """Save only what is in `changes`, and keep the rest."""
    if changes:
        book = await books.change(sessions, reader_id, book_id, changes)
    else:
        book = await books.find(sessions, reader_id, book_id)
    if book is None:
        raise not_found()
    return book


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[SavedBook]:
    return await books.find_all(sessions, reader_id)


def is_same(one: SharedBook, other: SharedBook) -> bool:
    """Whether two people mean the same book. Someone who added it by hand has no catalogue ID, so
    then the title and the author must match."""
    if one.catalogue_id and other.catalogue_id:
        return one.catalogue_id == other.catalogue_id
    if not one.author or not other.author:
        # One of them did not know who wrote it
        return _plain(one.title) == _plain(other.title)
    return (_plain(one.title), _plain(one.author)) == (_plain(other.title), _plain(other.author))


def _same_book(title: str, author: str, catalogue_id: str | None) -> str:
    """A code that is equal for the same book.

    That means the same catalogue ID or, for books added by hand, the same title and author in
    any mix of capitals. It is a hash, because Postgres cannot index very long titles.
    """
    words = catalogue_id or f"{_plain(title)}\n{_plain(author)}"
    return hashlib.sha256(words.encode()).hexdigest()


def _plain(text: str) -> str:
    # The same letter can be typed as one character or as two
    return unicodedata.normalize("NFC", unicodedata.normalize("NFC", text).casefold())
