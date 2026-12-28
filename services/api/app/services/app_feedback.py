"""What people think of Blurt, in their own words. Never who said it."""

from collections import Counter
from datetime import timedelta
from uuid import UUID

from app.core import usage
from app.core.errors import ApiError
from app.repositories import feedback
from app.repositories.database import Sessions
from app.repositories.tables import Feedback
from app.schemas.feedback import FeedbackRequest
from app.services.limits import today

KEEP_FOR = timedelta(days=90)


class SuggestionBox:
    """Saves each answer, up to a few a day from each reader, and for everyone together.

    We run one backend process, so it can count in memory. Saved, the counts would say who
    answered.
    """

    def __init__(self, sessions: Sessions, each_reader: int = 5, everyone: int = 500) -> None:
        self._sessions = sessions
        self._each_reader = each_reader
        self._everyone = everyone
        self._day = today()
        self._counts: Counter[UUID] = Counter()

    async def add(self, reader_id: UUID, answer: FeedbackRequest) -> None:
        # The dashboard's row for this request must not say who it was either
        usage.current().reader_id = None
        day = today()
        if self._day != day:
            self._day = day
            self._counts.clear()
        if self._counts[reader_id] >= self._each_reader or self._counts.total() >= self._everyone:
            raise ApiError(429, "daily_limit", "Thank you. You can tell us more tomorrow.")
        self._counts[reader_id] += 1
        try:
            # Not the time, or it could be matched with the reader's other requests
            await feedback.add(
                self._sessions, Feedback(day=day, feeling=answer.feeling, words=answer.words)
            )
        except BaseException:
            # Not saved, so it does not count
            self._counts[reader_id] -= 1
            raise
