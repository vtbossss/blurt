from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from app.schemas.books import NewBook
from app.schemas.friends import SharedBook
from app.schemas.text import at_most, something_on_one_line

CircleName = Annotated[str, AfterValidator(something_on_one_line), AfterValidator(at_most(40))]


class NewCircle(BaseModel):
    """`member_ids` are friends. With more than one, the circle needs a name."""

    book: NewBook
    member_ids: Annotated[list[UUID], Field(min_length=1, max_length=4)]
    name: CircleName | None = None


class CircleChange(BaseModel):
    name: CircleName


class PickedThought(BaseModel):
    """`text` is one of the takeaways of the entry, or a part of what they said, exactly as it is
    there."""

    entry_id: UUID
    # As long as the longest entry can be
    text: Annotated[str, Field(min_length=1, max_length=20_000)]


class NewThoughts(BaseModel):
    """Leave out `hidden`, and Blurt hides what looks like a spoiler."""

    thoughts: Annotated[list[PickedThought], Field(min_length=1, max_length=20)]
    hidden: bool | None = None


class ThoughtChange(BaseModel):
    hidden: bool


class MemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str


class ThoughtResponse(BaseModel):
    """`author_id` and `author_name` are `null` for the reader's own. Only those have `entry_id`."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    author_id: UUID | None
    author_name: str | None
    text: str
    hidden: bool
    entry_id: UUID | None
    created_at: datetime


class CircleResponse(BaseModel):
    """`members` leaves out the reader who asks. `name` is `null` for a circle of two."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str | None
    started_by_me: bool
    book: SharedBook
    members: list[MemberResponse]
    seen_at: datetime
    thoughts: list[ThoughtResponse]
