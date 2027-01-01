"""Playing a recap when someone opens their book. A new one only if they said something new."""

import asyncio
import logging
from collections import OrderedDict
from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager, nullcontext
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Literal
from uuid import UUID, uuid4

from app.clients.sarvam import Sarvam, unavailable
from app.core.errors import ApiError, not_found
from app.repositories import books, entries, recaps
from app.repositories.database import Sessions
from app.repositories.tables import Entry, Reader, Recap
from app.services import audio, speaking, voices, whole_book
from app.services import recaps as writing
from app.services.limits import RecapLimits, count_recap
from app.services.recordings import Turns
from app.services.script import letters_for
from app.services.takeaways import LANGUAGES

type Scope = Literal["recent", "whole_book"]
WRITERS = {"recent": writing.write, "whole_book": whole_book.write}
SECONDS = {"recent": writing.LONGEST_SECONDS, "whole_book": whole_book.LONGEST_SECONDS}
# Far longer than any recap. It only stops us from reading a broken file forever
LONGEST_SECONDS = 120
# How far over its usual length a recap can be before we want to know. The pauses between its
# sentences come on top of that length, and are about a fifth of it
A_LITTLE_OVER = 1.4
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
    _nothing: OrderedDict[tuple[UUID, Scope], None] = field(default_factory=OrderedDict)

    async def open(
        self, reader: Reader, address: str, book_id: UUID, scope: Scope
    ) -> tuple[Recap, bool]:
        """The recap to play. Says whether it is new.

        If we cannot make a new one now, the last one is better than silence.
        """
        if await books.find(self.sessions, reader.id, book_id) is None:
            raise not_found()
        # If the app asks twice, the second one waits and finds the saved recap
        async with self._turns.take((book_id, scope)):
            saved = await recaps.find(self.sessions, book_id, scope)
            journal = await entries.find_all(self.sessions, book_id)
            if not journal:
                raise _nothing_to_recap()
            language = _language(reader, journal)
            wanted = voices.wanted(reader.voice)
            up_to_date = saved is not None and (
                (saved.newest_entry_id, saved.language) == (journal[0].id, language)
            )
            if saved and up_to_date and voices.fits(saved.voice, wanted):
                return saved, False
            try:
                if scope == "whole_book" and self._said_once(journal):
                    # Both recaps would tell the same, so do not pay for it twice
                    recent, _ = await self.open(reader, address, book_id, "recent")
                    if saved and up_to_date and not voices.fits(recent.voice, wanted):
                        # It could not change its voice now, so a copy would change nothing
                        return saved, False
                    return await self._copy(recent, journal), True
                if saved and up_to_date:
                    # They only chose another voice, so do not pay to write it again
                    return await self._say_again(reader, address, saved, journal), True
                return await self._make(reader, address, book_id, journal, language, scope), True
            except ApiError as problem:
                if saved is None:
                    raise
                logger.info("Playing the last recap, because of %s", problem.code)
                return saved, False

    def look_again(self) -> None:
        """After two journals became one. A book can have older entries now that we did not see."""
        self._nothing.clear()

    async def _make(
        self,
        reader: Reader,
        address: str,
        book_id: UUID,
        journal: Sequence[Entry],
        language: str,
        scope: Scope,
    ) -> Recap:
        newest = journal[0].id
        if (newest, scope) in self._nothing:
            raise _nothing_to_recap()
        # Someone who types Hindi in English letters also reads it so
        script = letters_for(reader.script, journal[0].transcript, journal[0].language)
        wanted = voices.wanted(reader.voice)
        async with self._count(reader, address):
            words = await WRITERS[scope](self.sarvam, journal, language, script, self.gap)
            if words is None:
                self._nothing[newest, scope] = None
                if len(self._nothing) > REMEMBER_AT_MOST:
                    self._nothing.popitem(last=False)
                raise _nothing_to_recap()
            sound = await speaking.speak(self.sarvam, words.spoken, language, words.mood, wanted)
        seconds = await asyncio.to_thread(audio.length, sound, LONGEST_SECONDS)
        if seconds > SECONDS[scope] * A_LITTLE_OVER:
            # Speaking it again would cost as much again. If we see this often, lower the
            # language's speed in voices.py
            logger.warning("A %s recap in %s is %.0f seconds long", scope, language, seconds)
        recap = Recap(
            id=uuid4(),
            book_id=book_id,
            scope=scope,
            language=language,
            text_spoken=words.spoken,
            text_shown=words.shown,
            audio=sound,
            seconds=seconds,
            voice=voices.speaker(language, wanted),
            mood=words.mood,
            newest_entry_id=newest,
        )
        return await self._save(recap, journal)

    async def _say_again(
        self, reader: Reader, address: str, saved: Recap, journal: Sequence[Entry]
    ) -> Recap:
        """The same words in the voice they chose. It counts as a new recap, because speaking is
        most of what one costs."""
        wanted = voices.wanted(reader.voice)
        mood = saved.mood or "neutral"
        async with self._count(reader, address):
            sound = await speaking.speak(
                self.sarvam, saved.text_spoken, saved.language, mood, wanted
            )
        recap = Recap(
            id=uuid4(),
            book_id=saved.book_id,
            scope=saved.scope,
            language=saved.language,
            text_spoken=saved.text_spoken,
            text_shown=saved.text_shown,
            audio=sound,
            seconds=await asyncio.to_thread(audio.length, sound, LONGEST_SECONDS),
            voice=voices.speaker(saved.language, wanted),
            mood=saved.mood,
            newest_entry_id=saved.newest_entry_id,
        )
        return await self._save(recap, journal)

    def _count(self, reader: Reader, address: str) -> AbstractAsyncContextManager[None]:
        if self.sarvam.fake:
            # Free, so there is nothing to count
            return nullcontext()
        return count_recap(self.sessions, self.limits, reader.id, address)

    def _said_once(self, journal: Sequence[Entry]) -> bool:
        """With two entries, the recap of the last time can already leave out the first."""
        one_sitting = len(writing.sessions(journal, self.gap)) == 1
        return one_sitting and sum(1 for entry in journal if entry.takeaways) <= 1

    async def _copy(self, recent: Recap, journal: Sequence[Entry]) -> Recap:
        """The same recap, for the whole book."""
        sound = await recaps.find_audio_of(self.sessions, recent.id)
        if sound is None:
            raise unavailable()
        same = (
            "book_id",
            "language",
            "text_spoken",
            "text_shown",
            "seconds",
            "voice",
            "mood",
            "newest_entry_id",
        )
        values = {name: getattr(recent, name) for name in same}
        recap = Recap(id=uuid4(), scope="whole_book", audio=sound, **values)
        return await self._save(recap, journal)

    async def _save(self, recap: Recap, journal: Sequence[Entry]) -> Recap:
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
