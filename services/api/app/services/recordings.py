"""What we remember while we work, so nothing is paid for twice.

Only in memory, never on disk. Starting the backend again clears it, and it works because we run
one backend process.
"""

import asyncio
import hashlib
from collections import OrderedDict
from collections.abc import Hashable
from time import monotonic
from uuid import UUID
from weakref import WeakValueDictionary

from app.clients.sarvam import Transcript

# The app sends a failed recording again the next time it opens
REMEMBER_SECONDS = 24 * 60 * 60
REMEMBER_AT_MOST = 500

# The text of each part we already have, by its place in the recording
type HeardParts = dict[int, Transcript]


class Turns:
    """One at a time for each thing, such as a recording or a book's recap."""

    def __init__(self) -> None:
        self._locks: WeakValueDictionary[Hashable, asyncio.Lock] = WeakValueDictionary()

    def take(self, thing: Hashable) -> asyncio.Lock:
        return self._locks.setdefault(thing, asyncio.Lock())


class Recordings:
    def __init__(self) -> None:
        self._turns = Turns()
        self._heard: OrderedDict[tuple[UUID, str], tuple[float, HeardParts]] = OrderedDict()

    def turn(self, book_id: UUID, client_id: str) -> asyncio.Lock:
        """Hold this while working on a recording.

        On a weak connection, the app can send it again while the first try is still running.
        The second one then waits, and finds the saved entry.
        """
        return self._turns.take((book_id, client_id))

    def heard(self, reader_id: UUID, recording: bytes) -> HeardParts:
        """The parts that an earlier try already turned into text. Add new ones to it."""
        now = monotonic()
        while self._heard and next(iter(self._heard.values()))[0] <= now:
            self._heard.popitem(last=False)
        key = _key(reader_id, recording)
        if key not in self._heard:
            self._heard[key] = (now + REMEMBER_SECONDS, {})
            if len(self._heard) > REMEMBER_AT_MOST:
                self._heard.popitem(last=False)
        return self._heard[key][1]

    def forget(self, reader_id: UUID, recording: bytes) -> None:
        """Once the words are saved, or there were none."""
        self._heard.pop(_key(reader_id, recording), None)

    def forget_reader(self, reader_id: UUID) -> None:
        for key in [key for key in self._heard if key[0] == reader_id]:
            del self._heard[key]


def _key(reader_id: UUID, recording: bytes) -> tuple[UUID, str]:
    return reader_id, hashlib.sha256(recording).hexdigest()
