"""What one request used. Only numbers and names of things, never what someone said."""

from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Literal
from uuid import UUID

# "language" finds the one that someone typed in, and "chapter" the one they are in, if they say it.
# "progress" finds how far they say they are, and "story" how far they must be from what happened.
# "script" writes the same words in English letters. "choice" finds what matters most, and
# "spoilers" what gives away the story. "blurts" checks one before it is public. "recap" writes a
# recap, and "voice" speaks it.
# For the check with the book: "photo" reads a page, and "page" finds its ideas. "check" compares
# ideas with what someone said, "words" puts them in their language, and "question" asks them one.
# "ideas" writes those of a book that we do not know yet
type Job = Literal[
    "speech",
    "language",
    "takeaways",
    "choice",
    "chapter",
    "progress",
    "story",
    "script",
    "spoilers",
    "blurts",
    "recap",
    "voice",
    "photo",
    "page",
    "check",
    "ideas",
    "words",
    "question",
]
type Unit = Literal["seconds", "characters", "tokens", "pages"]
# Sarvam may charge for "ok", and also for "failed", "no_answer" and "stopped", because it had
# the work by then. It does not charge for the others.
type Result = Literal[
    "ok",
    "busy",
    "refused",
    "no_credits",
    "wrong_key",
    "unreachable",
    "failed",
    "no_answer",
    "stopped",
]
MAY_COST: frozenset[Result] = frozenset({"ok", "failed", "no_answer", "stopped"})


@dataclass
class SarvamCall:
    job: Job
    model: str
    # Ready-made answers cost nothing, so they never count as spending
    fake: bool
    unit: Unit
    amount_in: float
    # Only for tokens. The ones Sarvam writes cost more than the ones it reads
    amount_out: float | None = None
    language: str | None = None
    # Until we hear back, we stopped waiting
    result: Result = "stopped"
    milliseconds: int = 0
    # The other account paid for it
    backup: bool = False


@dataclass
class Usage:
    reader_id: UUID | None = None
    error_code: str | None = None
    # An open app asks this again and again. A row for each would hide what people really do
    routine: bool = False
    calls: list[SarvamCall] = field(default_factory=list)

    def may_have_paid_for(self, job: Job) -> bool:
        return any(call.job == job and call.result in MAY_COST for call in self.calls)

    def may_have_paid(self) -> bool:
        return any(call.result in MAY_COST for call in self.calls)

    def speech_seconds_charged(self) -> float:
        """How much speech Sarvam may have charged for."""
        return sum(
            call.amount_in
            for call in self.calls
            if call.job == "speech" and call.result in MAY_COST
        )


_current: ContextVar[Usage | None] = ContextVar("usage", default=None)


def start() -> Usage:
    """Begin a new record. Everything this request does from here adds to it."""
    usage = Usage()
    _current.set(usage)
    return usage


def current() -> Usage:
    """This request's record. Outside a request, one that nobody saves."""
    return _current.get() or Usage()
