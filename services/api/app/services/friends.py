"""Friends: other guests, who accepted an invite. They see a name, and which books someone reads.

An invite can also be to a circle."""

import secrets
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.core.errors import ApiError, not_found
from app.repositories import friends, profiles
from app.repositories.database import Sessions
from app.repositories.friends import Accepted, Friend, OpenedInvite
from app.services.circles import MOST_CIRCLES, MOST_PEOPLE, circle_full, too_many_circles
from app.services.limits import day_began
from app.services.readers import hash_secret

CODE_BYTES = 24
WORKS_FOR = timedelta(days=7)
MOST_USES = 10
MOST_INVITES_A_DAY = 10
MAX_FRIENDS = 50
MOST_BOOKS = 10


@dataclass(frozen=True)
class NewInvite:
    # Hidden if it is ever printed
    code: str = field(repr=False)
    expires_at: datetime


async def invite(sessions: Sessions, reader_id: UUID, circle_id: UUID | None = None) -> NewInvite:
    profile = await profiles.find(sessions, reader_id)
    if profile is None or not profile.name:
        raise _name_needed()
    new = NewInvite(secrets.token_urlsafe(CODE_BYTES), datetime.now(UTC) + WORKS_FOR)
    made = await friends.add_invite(
        sessions,
        reader_id,
        hash_secret(new.code),
        circle_id,
        expires_at=new.expires_at,
        day_began=day_began(),
        at_most=MOST_INVITES_A_DAY,
        most_people=MOST_PEOPLE,
    )
    match made:
        case "not_found":
            raise not_found()
        case "full":
            raise circle_full()
        case "too_many":
            message = "That is a lot of invites for one day. You can make more tomorrow."
            raise ApiError(429, "daily_limit", message)
    return new


async def cancel_invites(sessions: Sessions, reader_id: UUID) -> None:
    await friends.cancel_invites(sessions, reader_id)


async def open_invite(sessions: Sessions, reader_id: UUID, code: str) -> OpenedInvite:
    """Who and what it is from. This changes nothing."""
    opened = await friends.open_invite(sessions, hash_secret(code), reader_id, most_uses=MOST_USES)
    if opened is None:
        raise not_found()
    return opened


async def accept(sessions: Sessions, reader_id: UUID, code: str) -> Accepted:
    answer = await friends.accept(
        sessions,
        hash_secret(code),
        reader_id,
        most_uses=MOST_USES,
        most_friends=MAX_FRIENDS,
        most_people=MOST_PEOPLE,
        most_circles=MOST_CIRCLES,
    )
    match answer:
        case Accepted():
            return answer
        case "full":
            raise circle_full()
        case "too_many_circles":
            raise too_many_circles()
        case "own":
            raise ApiError(422, "invalid_input", "This is your own invite. Send it to a friend.")
        case "no_name":
            raise _name_needed()
        case "too_many":
            message = f"One of you already has {MAX_FRIENDS} friends in Blurt."
            raise ApiError(422, "invalid_input", message)
        case _:
            raise not_found()


async def find_all(sessions: Sessions, reader_id: UUID) -> Sequence[Friend]:
    return await friends.find_all(sessions, reader_id, most_books=MOST_BOOKS)


async def remove(sessions: Sessions, reader_id: UUID, friend_id: UUID) -> None:
    if not await friends.remove(sessions, reader_id, friend_id):
        raise not_found()


def _name_needed() -> ApiError:
    return ApiError(409, "name_needed", "Add your name first, so your friend knows it is you.")
