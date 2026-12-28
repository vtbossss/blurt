from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.new_fields import without_default
from app.schemas.text import on_one_line, something_on_one_line

# For a title or an author. Some titles in the catalogue are very long
MAX_LETTERS = 500


Line = Annotated[
    str,
    StringConstraints(min_length=1, max_length=MAX_LETTERS),
    AfterValidator(something_on_one_line),
]
LineOrNothing = Annotated[
    str, StringConstraints(max_length=MAX_LETTERS), AfterValidator(on_one_line)
]
# Exactly what a search gives. The app shows covers by itself, so no other address may get in
CoverUrl = Annotated[
    str, StringConstraints(pattern=r"^https://covers\.openlibrary\.org/b/id/[0-9]{1,12}-M\.jpg$")
]
CatalogueId = Annotated[str, StringConstraints(pattern=r"^/works/OL[0-9]{1,12}W$")]


class BookMatch(BaseModel):
    """A book in the catalogue that the reader may mean. Not saved until they add it."""

    model_config = ConfigDict(from_attributes=True)

    title: str
    author: str
    cover_url: str | None
    catalogue_id: str


class NewBook(BaseModel):
    """Send a match as it is. For a book added by hand, send only the title, and the author if they
    know it."""

    title: Line
    author: LineOrNothing = ""
    cover_url: CoverUrl | None = None
    catalogue_id: CatalogueId | None = None


class BookChange(BaseModel):
    """Leave it out to keep it."""

    hidden_from_friends: bool = False


class BookResponse(BaseModel):
    """A book in the reader's journal."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    author: str
    cover_url: str | None
    catalogue_id: str | None
    # From the newest entry that has one, so the app can suggest the next
    last_chapter: str | None
    last_read_at: datetime | None
    entry_count: int
    hidden_from_friends: Annotated[bool, Field(json_schema_extra=without_default)] = False
