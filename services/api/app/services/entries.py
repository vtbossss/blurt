"""What readers say about a book: from a recording or typed text to a saved entry, and changing it
later."""

import asyncio
from collections.abc import Coroutine, Sequence
from contextlib import AbstractAsyncContextManager, nullcontext
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.clients.sarvam import LONGEST_HINT, Sarvam
from app.core.errors import not_found
from app.repositories import books, entries
from app.repositories.books import SavedBook
from app.repositories.database import Sessions
from app.repositories.tables import Entry
from app.services import chapters, progress, story, takeaways, transcripts, typed
from app.services.limits import SpeechLimits, count_typing
from app.services.progress import HowFar
from app.services.recordings import Recordings
from app.services.script import letters_for, show, typed_in_english_letters
from app.services.story import Event
from app.services.takeaways import Notes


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
    said: bytes | str,
    max_seconds: int,
    script: str | None,
    new_session: bool = False,
) -> tuple[Entry, bool]:
    """Turn a recording, or what they typed, into a saved entry. Says whether it is new.

    The same one sent again gives back the same entry, and costs nothing.
    """
    book = await books.find(sessions, reader_id, book_id)
    if book is None:
        raise not_found()
    async with recordings.turn(book_id, client_id):
        saved = await entries.find_by_client_id(sessions, book_id, client_id)
        if saved:
            return saved, False
        if isinstance(said, str):
            counted: AbstractAsyncContextManager[None] = (
                nullcontext() if sarvam.fake else count_typing(sessions, limits, reader_id, address)
            )
            async with counted:
                words = await typed.read(sarvam, said)
                script = letters_for(script, words.text, words.language)
                writing = takeaways.write(
                    sarvam,
                    words.text,
                    words.language,
                    typed=True,
                    in_english_letters=script == "latin"
                    and typed_in_english_letters(words.text, words.language),
                )
                notes, chapter, how_far, event = await _with_place(
                    sarvam, book, writing, words.text, chapter
                )
            # Their own words stay exactly as they typed them
            shown = words.text
            shown_takeaways = await show(sarvam, notes.takeaways, script)
        else:
            words = await transcripts.transcribe(
                sarvam,
                sessions,
                limits,
                reader_id,
                address,
                said,
                max_seconds,
                heard=recordings.heard(reader_id, said),
                hints=_hints(book),
            )
            # Neither of these can fail. At worst, there are no takeaways, or the words stay as
            # they are
            writing = takeaways.write(sarvam, words.text, words.language)
            notes, chapter, how_far, event = await _with_place(
                sarvam, book, writing, words.text, chapter
            )
            shown, *shown_takeaways = await show(sarvam, [words.text, *notes.takeaways], script)
        try:
            added = await entries.add(
                sessions,
                book_id,
                client_id,
                chapter=chapter,
                page=how_far.page,
                percent=how_far.percent,
                at_least=await _suggest(sessions, book, how_far, event),
                event=event.name if event else None,
                pages=how_far.pages,
                typed=isinstance(said, str),
                language=words.language,
                transcript=words.text,
                transcript_shown=shown,
                takeaways=shown_takeaways,
                mood=notes.mood,
                has_idea=notes.has_idea,
                new_session=new_session,
            )
        except IntegrityError:
            # The reader deleted everything while we were listening, so the book is gone
            if isinstance(said, bytes):
                recordings.forget(reader_id, said)
            raise not_found() from None
    if isinstance(said, bytes):
        recordings.forget(reader_id, said)
    return added


async def _with_place(
    sarvam: Sarvam, book: SavedBook, writing: Coroutine[Any, Any, Notes], words: str, chapter: str
) -> tuple[Notes, str, HowFar, Event | None]:
    """The takeaways, and where they are in the book. All at once, so nobody waits longer.

    A chapter from the app comes first. The last one is what they told about the story.
    """

    async def find_chapter() -> str:
        return chapter or await chapters.find(sarvam, words)

    notes, said, how_far, event = await asyncio.gather(
        writing,
        find_chapter(),
        progress.find(sarvam, words),
        story.find(sarvam, book.title, book.author, words),
    )
    return notes, said, how_far, event


async def _suggest(
    sessions: Sessions, book: SavedBook, how_far: HowFar, event: Event | None
) -> int | None:
    """How far they must be at least, if they did not say it and we do not know it already."""
    if event is None or how_far.page or how_far.percent:
        return None
    place = story.learned(event, await entries.find_places(sessions, event.name))
    return place if place > (book.percent or 0) else None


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
