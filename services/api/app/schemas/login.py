from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.services.login_email import AppLanguage

# The longest that an email can be
Email = Annotated[str, Field(min_length=3, max_length=254)]


class LoginResponse(BaseModel):
    """`email` is shortened, such as `as…@example.com`. `null` for a guest."""

    email: str | None


class CodeRequest(BaseModel):
    email: Email
    # The language of the app, for the words in the email
    language: AppLanguage = "en"


class LoginRequest(BaseModel):
    email: Email
    code: Annotated[str, Field(pattern=r"^[0-9]{6}$")]
    # Their yes, after `needs_yes`. Nobody can undo it
    join: bool = False


class MovedBook(BaseModel):
    """A book that was in both journals. Its entries now have the ID in `to`."""

    from_: Annotated[UUID, Field(serialization_alias="from")]
    to: UUID


class NeedsYes(BaseModel):
    """How many books would join the journal of the email."""

    books: int


class LoggedInResponse(LoginResponse):
    """`joined` if this device now opens a journal that the email had already.

    With `needs_yes`, nothing has changed: both journals have something, so ask the reader first.
    """

    joined: bool
    moved_books: list[MovedBook]
    needs_yes: NeedsYes | None
