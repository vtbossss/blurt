"""Playing a recap when someone opens their book. A new one only if they said something new."""

import asyncio
import logging
from collections import OrderedDict
from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager, nullcontext
from dataclasses import dataclass, field
from datetime import timedelta
from uuid import UUID, uuid4

from app.clients.sarvam import Sarvam, unavailable
from app.core.errors import ApiError, not_found
from app.repositories import books, entries, recaps
from app.repositories.database import Sessions
from app.repositories.tables import Entry, Reader, Recap
from app.services import audio, voices
from app.services.limits import RecapLimits, count_recap
from app.services.recaps import write
from app.services.recordings import Turns
from app.services.takeaways import LANGUAGES

RECENT = "recent"
# Far longer than any recap. It only stops us from reading a broken file forever
LONGEST_SECONDS = 120
REMEMBER_AT_MOST = 1000

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RecapMaker:
    """What making a recap needs, and what we remember while we do. We run one backend process."""

    sarvam: Sarvam
    sessions: Sessions
    limits: RecapLimits
    gap: timedelta
    _turns: Turns = field(default_factory=Turns)
    # Newest entries of books where nothing is about the book, so we do not pay to look again
    _nothing: OrderedDict[UUID, None] = field(default_factory=OrderedDict)

    async def open(self, reader: Reader, book_id: UUID) -> tuple[Recap, bool]:
        """The recap to play. Says whether it is new.

        If we cannot make a new one now, the last one is better than silence.
        """
        if await books.find(self.sessions, reader.id, book_id) is None:
            raise not_found()
        # If the app asks twice, the second one waits and finds the saved recap
        async with self._turns.take(book_id):
            saved = await recaps.find(self.sessions, book_id, RECENT)
            journal = await entries.find_all(self.sessions, book_id)
            if not journal:
                raise _nothing_to_recap()
            language = _language(reader, journal)
            if saved and (saved.newest_entry_id, saved.language) == (journal[0].id, language):
                return saved, False
            try:
                return await self._make(reader, book_id, journal, language), True
            except ApiError as problem:
                if saved is None:
                    raise
                logger.info("Playing the last recap, because of %s", problem.code)
                return saved, False

    async def _make(
        self, reader: Reader, book_id: UUID, journal: Sequence[Entry], language: str
    ) -> Recap:
        newest = journal[0].id
        if newest in self._nothing:
            raise _nothing_to_recap()
        counted: AbstractAsyncContextManager[None]
        if self.sarvam.fake:
            # Free, so there is nothing to count
            counted = nullcontext()
        else:
            counted = count_recap(self.sessions, self.limits, reader.id)
        async with counted:
            words = await write(self.sarvam, journal, language, reader.script, self.gap)
            if words is None:
                self._nothing[newest] = None
                if len(self._nothing) > REMEMBER_AT_MOST:
                    self._nothing.popitem(last=False)
                raise _nothing_to_recap()
            sound = await voices.speak(self.sarvam, words.spoken, language)
        recap = Recap(
            id=uuid4(),
            book_id=book_id,
            scope=RECENT,
            language=language,
            text_spoken=words.spoken,
            text_shown=words.shown,
            audio=sound,
            seconds=await asyncio.to_thread(audio.length, sound, LONGEST_SECONDS),
            newest_entry_id=newest,
        )
        if not await recaps.replace(self.sessions, recap, journal):
            logger.info("An entry changed while we made its recap, so it was not saved")
            raise unavailable()
        return recap


async def find_audio(sessions: Sessions, reader_id: UUID, recap_id: UUID) -> bytes:
    sound = await recaps.find_audio(sessions, reader_id, recap_id)
    if sound is None:
        raise not_found()
    return sound


def _language(reader: Reader, journal: Sequence[Entry]) -> str:
    """The one they chose, or else the one they spoke last."""
    spoken = (entry.language for entry in journal if entry.language)
    language = reader.language or next(spoken, None)
    if language not in LANGUAGES:
        raise ApiError(
            422, "language_not_supported", "Blurt can't speak that language yet. Choose another."
        )
    return language


def _nothing_to_recap() -> ApiError:
    return ApiError(422, "nothing_to_recap", "There is nothing to recap for this book yet.")
