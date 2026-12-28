"""Circles: 2 to 5 people who read one book together, and share single thoughts about it."""

import asyncio
import logging
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError, not_found
from app.repositories import circles
from app.repositories.books import SharedBook
from app.repositories.circles import NewThought, OwnEntry, SeenCircle
from app.repositories.database import Sessions
from app.services.books import is_same
from app.services.limits import SpoilerChecks

# With the one who started it
MOST_PEOPLE = 5
MOST_CIRCLES = 20
# In one answer. The app shows the newest week, and what is new
MOST_THOUGHTS = 100
# From one person in one circle. It only stops strangers from filling our database
MOST_SHARED = 1000

# Better to hide one thought too many. In our tries, this missed no spoiler, and hid 1 of 12 others
LOOKS_LIKE_A_SPOILER = 0.35
# It takes about a quarter of a second
WAIT_FOR_SPOILERS = 3.0
SPOILS = "It tells what happens to someone, a secret, a death, who did it, or how something ends"
SAFE = "It is a feeling, an opinion, an idea, a question, a memory, or how the book is written"

logger = logging.getLogger(__name__)


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[SeenCircle]:
    return await circles.find_all(sessions, reader_id, most_thoughts=MOST_THOUGHTS)


async def find(sessions: Sessions, reader_id: UUID, circle_id: UUID) -> SeenCircle:
    """Not found if they are not in it, as if it did not exist."""
    found = await circles.find_all(sessions, reader_id, most_thoughts=MOST_THOUGHTS, only=circle_id)
    if not found:
        raise not_found()
    return found[0]


async def start(
    sessions: Sessions,
    reader_id: UUID,
    member_ids: Sequence[UUID],
    book: SharedBook,
    name: str | None,
) -> tuple[SeenCircle, bool]:
    """Start a circle, or give back the one that the same people have. Says whether it is new."""
    friends = list(dict.fromkeys(member_ids))
    if len(friends) > 1 and not name:
        raise ApiError(422, "invalid_input", "Give your circle a name.")
    answer = await circles.start(
        sessions,
        reader_id,
        friends,
        book,
        # Two people are "You and Asha"
        name if len(friends) > 1 else None,
        is_same=is_same,
        most_circles=MOST_CIRCLES,
    )
    match answer:
        case "not_found":
            raise not_found()
        case "too_many":
            raise too_many_circles()
        case circle_id, is_new:
            return await find(sessions, reader_id, circle_id), is_new


async def rename(sessions: Sessions, reader_id: UUID, circle_id: UUID, name: str) -> SeenCircle:
    match await circles.rename(sessions, reader_id, circle_id, name):
        case "not_found":
            raise not_found()
        case "no_name":
            raise ApiError(422, "invalid_input", "A circle of two has no name of its own.")
    return await find(sessions, reader_id, circle_id)


async def remove_member(
    sessions: Sessions, reader_id: UUID, circle_id: UUID, member_id: UUID
) -> None:
    if not await circles.remove_member(sessions, reader_id, circle_id, member_id):
        raise not_found()


async def see(sessions: Sessions, reader_id: UUID, circle_id: UUID) -> None:
    if not await circles.see(sessions, reader_id, circle_id):
        raise not_found()


async def share(
    sarvam: Sarvam,
    sessions: Sessions,
    checks: SpoilerChecks,
    reader_id: UUID,
    circle_id: UUID,
    picked: Sequence[tuple[UUID, str]],
    hidden: bool | None,
) -> SeenCircle:
    """Share thoughts from the reader's own journal. Without `hidden`, we look for spoilers."""
    circle = await find(sessions, reader_id, circle_id)
    entries = await circles.find_own_entries(sessions, reader_id, {one for one, _ in picked})
    shared = await circles.find_shared(sessions, reader_id, circle_id)
    # Sent again on a weak connection, it is fine, also if they corrected the entry since
    new = [thought for thought in dict.fromkeys(picked) if thought not in shared]
    for entry_id, text in new:
        entry = entries.get(entry_id)
        if entry is None:
            raise not_found()
        _check(entry, circle.book, text)
    if not new:
        return circle
    if hidden is None:
        spoilers = await _find_spoilers(sarvam, checks, reader_id, [text for _, text in new])
    else:
        spoilers = [hidden] * len(new)
    thoughts = [
        NewThought(entry_id, text, hide)
        for (entry_id, text), hide in zip(new, spoilers, strict=True)
    ]
    try:
        answer = await circles.share(sessions, reader_id, circle_id, thoughts, at_most=MOST_SHARED)
    except IntegrityError:
        # They deleted the entry at the same moment
        raise not_found() from None
    match answer:
        case "not_found":
            raise not_found()
        case "too_many":
            message = f"You can share up to {MOST_SHARED} thoughts in one circle."
            raise ApiError(422, "invalid_input", message)
    return await find(sessions, reader_id, circle_id)


async def hide(
    sessions: Sessions, reader_id: UUID, circle_id: UUID, thought_id: UUID, hidden: bool
) -> SeenCircle:
    if not await circles.hide(sessions, reader_id, circle_id, thought_id, hidden):
        raise not_found()
    return await find(sessions, reader_id, circle_id)


async def take_back(sessions: Sessions, reader_id: UUID, circle_id: UUID, thought_id: UUID) -> None:
    if not await circles.take_back(sessions, reader_id, circle_id, thought_id):
        raise not_found()


def circle_full() -> ApiError:
    return ApiError(409, "circle_full", f"This circle already has {MOST_PEOPLE} people.")


def too_many_circles() -> ApiError:
    message = f"One of you is already in {MOST_CIRCLES} circles."
    return ApiError(422, "invalid_input", message)


def _check(entry: OwnEntry, book: SharedBook, text: str) -> None:
    """Only what is in the journal can be shared, and only where it belongs."""
    if not is_same(entry.book, book):
        raise ApiError(422, "invalid_input", "This thought is about another book.")
    is_theirs = text in entry.takeaways or (text.strip() and text in entry.transcript_shown)
    if not is_theirs:
        raise ApiError(422, "invalid_input", "Pick a thought from your journal.")


async def _find_spoilers(
    sarvam: Sarvam, checks: SpoilerChecks, reader_id: UUID, texts: Sequence[str]
) -> list[bool]:
    """Which of them give away the story. All of them, if we cannot look: a tap shows them again."""
    if not sarvam.fake and not checks.take(reader_id, len(texts)):
        return [True] * len(texts)
    question = (
        "Would this thought about a book spoil the story for a friend who reads the same book, and "
        "may not be as far? The thought: "
    )
    try:
        async with asyncio.timeout(WAIT_FOR_SPOILERS):
            likely = await sarvam.judge(
                "spoilers",
                about="A reader shares thoughts about a book with a friend.",
                questions=[question + text for text in texts],
                yes=SPOILS,
                no=SAFE,
            )
    except (ApiError, TimeoutError):
        logger.warning("Shared thoughts stay hidden, because Sarvam did not look for spoilers")
        return [True] * len(texts)
    return [chance >= LOOKS_LIKE_A_SPOILER for chance in likely]
