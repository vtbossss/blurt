from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints

# Any text, because a wrong code is "not found", and not a mistake in the request
Code = Annotated[str, StringConstraints(max_length=200)]


class NewInviteResponse(BaseModel):
    """The app makes a link from the code. It is shown only this once."""

    model_config = ConfigDict(from_attributes=True)

    code: str
    expires_at: datetime


class InviteCode(BaseModel):
    code: Code


class InviteResponse(BaseModel):
    """Who the invite is from."""

    from_name: str


class AcceptedResponse(BaseModel):
    friend_id: UUID


class SharedBook(BaseModel):
    """A book as others see it. Never its ID, or anything about its entries."""

    model_config = ConfigDict(from_attributes=True)

    title: str
    author: str
    cover_url: str | None
    catalogue_id: str | None


class Reading(BaseModel):
    """`last_read_at` is the start of that day. A friend does not need the hour."""

    model_config = ConfigDict(from_attributes=True)

    book: SharedBook
    last_read_at: datetime


class FriendResponse(BaseModel):
    """All that a friend can see."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    reading: list[Reading]
