from uuid import UUID

from fastapi import APIRouter, Request, status

from app.api.reader import CurrentReader
from app.schemas.friends import (
    AcceptedResponse,
    FriendResponse,
    InviteCode,
    InviteResponse,
    NewInvite,
    NewInviteResponse,
)
from app.services import friends

router = APIRouter(prefix="/v1")


@router.post("/invites", status_code=status.HTTP_201_CREATED)
async def create_invite(
    request: Request, reader: CurrentReader, invite: NewInvite | None = None
) -> NewInviteResponse:
    """Make a link that works for 7 days, for up to 10 people. The code is shown only this once.

    With `circle_id`, it is also an invite to that circle. First tell the reader that friends will
    see their name and the books they read.
    """
    circle_id = invite.circle_id if invite else None
    new = await friends.invite(request.app.state.sessions, reader.id, circle_id)
    return NewInviteResponse.model_validate(new)


@router.delete("/invites", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_invites(request: Request, reader: CurrentReader) -> None:
    """Every link that this reader made stops working. Friends stay."""
    await friends.cancel_invites(request.app.state.sessions, reader.id)


@router.post("/invites/open")
async def open_invite(
    request: Request, reader: CurrentReader, invite: InviteCode
) -> InviteResponse:
    """See who an invite is from. This changes nothing."""
    opened = await friends.open_invite(request.app.state.sessions, reader.id, invite.code)
    return InviteResponse.model_validate(opened)


@router.post("/invites/accept")
async def accept_invite(
    request: Request, reader: CurrentReader, invite: InviteCode
) -> AcceptedResponse:
    """Become friends with who made it. Doing it twice is fine.

    First tell the reader that friends will see their name and the books they read.
    """
    accepted = await friends.accept(request.app.state.sessions, reader.id, invite.code)
    return AcceptedResponse.model_validate(accepted)


@router.get("/friends")
async def list_friends(request: Request, reader: CurrentReader) -> list[FriendResponse]:
    """The reader's friends, newest first, and what each of them reads now."""
    found = await friends.find_all(request.app.state.sessions, reader.id)
    return [FriendResponse.model_validate(friend) for friend in found]


@router.delete("/friends/{friend_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_friend(request: Request, reader: CurrentReader, friend_id: UUID) -> None:
    """Stop being friends, for both at once. The reader's open invites stop working too."""
    await friends.remove(request.app.state.sessions, reader.id, friend_id)
