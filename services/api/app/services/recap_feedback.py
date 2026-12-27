"""What readers thought of how a recap sounded. Only what they chose, never who or which words."""

from collections import OrderedDict
from dataclasses import dataclass, field
from uuid import UUID

from app.core import usage
from app.core.errors import not_found
from app.repositories import recaps
from app.repositories.database import Sessions
from app.repositories.tables import RecapFeedback
from app.schemas.recaps import FeedbackReason
from app.services.limits import today

REMEMBER_AT_MOST = 10_000


@dataclass(frozen=True)
class FeedbackBox:
    """We run one backend process, so it can remember which recaps already have an answer.

    Only in memory: saved, it would say who answered.
    """

    sessions: Sessions
    _answered: OrderedDict[UUID, None] = field(default_factory=OrderedDict)

    async def add(self, reader_id: UUID, recap_id: UUID, reason: FeedbackReason) -> None:
        """Only the first answer for each recap counts, so a double tap is not two people."""
        # The dashboard's row for this request must not say who it was either
        usage.current().reader_id = None
        recap = await recaps.find_owned(self.sessions, reader_id, recap_id)
        if recap is None:
            raise not_found()
        if recap_id in self._answered:
            return
        self._answered[recap_id] = None
        if len(self._answered) > REMEMBER_AT_MOST:
            self._answered.popitem(last=False)
        try:
            await recaps.add_feedback(
                self.sessions,
                RecapFeedback(
                    # Not the time, or it could be matched with the reader's other requests
                    day=today(),
                    reason=reason,
                    scope=recap.scope,
                    language=recap.language,
                    voice=recap.voice,
                    mood=recap.mood,
                ),
            )
        except BaseException:
            # Not saved, so they can try again
            self._answered.pop(recap_id, None)
            raise
