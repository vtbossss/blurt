"""What readers say about a book: from a recording to a saved entry, and changing it later."""

from collections.abc import Sequence
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.clients.sarvam import LONGEST_HINT, Sarvam
from app.core.errors import not_found
from app.repositories import books, entries
from app.repositories.books import SavedBook
from app.repositories.database import Sessions
from app.repositories.tables import Entry
from app.services import takeaways, transcripts
from app.services.limits import SpeechLimits
from app.services.recordings import Recordings
from app.services.script import show


async def add(
    sarvam: Sarvam,
    sessions: Sessions,
    limits: SpeechLimits,
    recordings: Recordings,
    reader_id: UUID,
    address: str,
    book_id: UUID,
    *,
    client_id: str,
    chapter: str,
    recording: bytes,
    max_seconds: int,
    script: str | None,
) -> tuple[Entry, bool]:
    """Turn a recording into a saved entry. Says whether it is new.

    The same recording sent again gives back the same entry, and costs nothing.
    """
    book = await books.find(sessions, reader_id, book_id)
    if book is None:
        raise not_found()
    async with recordings.turn(book_id, client_id):
        saved = await entries.find_by_client_id(sessions, book_id, client_id)
        if saved:
            return saved, False
        said = await transcripts.transcribe(
            sarvam,
            sessions,
            limits,
            reader_id,
            address,
            recording,
            max_seconds,
            heard=recordings.heard(reader_id, recording),
            hints=_hints(book),
        )
        # Neither of these can fail. At worst, there are no takeaways, or the words stay as they are
        notes = await takeaways.write(sarvam, said.text, said.language)
        shown, *shown_takeaways = await show(sarvam, [said.text, *notes.takeaways], script)
        try:
            added = await entries.add(
                sessions,
                book_id,
                client_id,
                chapter=chapter,
                language=said.language,
                transcript=said.text,
                transcript_shown=shown,
                takeaways=shown_takeaways,
                mood=notes.mood,
            )
        except IntegrityError:
            # The reader deleted everything while we were listening, so the book is gone
            recordings.forget(reader_id, recording)
            raise not_found() from None
    recordings.forget(reader_id, recording)
    return added


async def find_all(sessions: Sessions, reader_id: UUID, book_id: UUID) -> Sequence[Entry]:
    if await books.find(sessions, reader_id, book_id) is None:
        raise not_found()
    return await entries.find_all(sessions, book_id)


async def change(
    sessions: Sessions, reader_id: UUID, entry_id: UUID, changes: dict[str, Any]
) -> Entry:
    """Save only what is in `changes`, and keep the rest."""
    if changes:
        entry = await entries.change(sessions, reader_id, entry_id, changes)
    else:
        entry = await entries.find(sessions, reader_id, entry_id)
    if entry is None:
        raise not_found()
    return entry


async def remove(sessions: Sessions, reader_id: UUID, entry_id: UUID) -> None:
    if not await entries.remove(sessions, reader_id, entry_id):
        raise not_found()


def _hints(book: SavedBook) -> list[str]:
    """Names the reader may say. Sarvam wants no commas in them, and refuses long ones."""
    names = (" ".join(name.replace(",", " ").split()) for name in (book.title, book.author))
    return list(dict.fromkeys(_shorten(name) for name in names if name))


def _shorten(name: str) -> str:
    if len(name) <= LONGEST_HINT:
        return name
    # Only whole words, unless the first one is already too long
    return name[: LONGEST_HINT + 1].rpartition(" ")[0] or name[:LONGEST_HINT]
