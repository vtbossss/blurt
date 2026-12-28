from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict

from app.schemas.books import Line
from app.schemas.entries import ClientId
from app.schemas.text import at_most, something_on_one_line

# Longer than this would copy the book
Phrase = Annotated[str, AfterValidator(something_on_one_line), AfterValidator(at_most(200))]


class NewPin(BaseModel):
    """`entry_id` is only for a phrase from the journal, and gives the pin its book. For a typed
    one, send `book_id`, only a title and an author, or no book."""

    client_id: ClientId
    text: Phrase
    entry_id: UUID | None = None
    book_id: UUID | None = None
    book_title: Line | None = None
    book_author: Line | None = None


class PinChange(BaseModel):
    text: Phrase


class PinResponse(BaseModel):
    """A phrase on the reader's own page. `entry_id` is `null` if they typed it."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    client_id: str
    text: str
    book_id: UUID | None
    book_title: str | None
    book_author: str | None
    entry_id: UUID | None
    created_at: datetime
