from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.schemas.cover import CoverShown, CoverUrl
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
# More than any book has. It only stops mistakes
MOST_PAGES = 20_000
Page = Annotated[int, Field(ge=1, le=MOST_PAGES)]
Percent = Annotated[int, Field(ge=1, le=100)]
CatalogueId = Annotated[str, StringConstraints(pattern=r"^/works/OL[0-9]{1,12}W$")]


class BookMatch(BaseModel):
    """A book in the catalogue that the reader may mean. Not saved until they add it."""

    model_config = ConfigDict(from_attributes=True)

    title: str
    author: str
    cover_url: CoverShown
    catalogue_id: str


class NewBook(BaseModel):
    """Send a match as it is. For a book added by hand, send only the title, and the author if they
    know it."""

    title: Line
    author: LineOrNothing = ""
    cover_url: CoverUrl | None = None
    catalogue_id: CatalogueId | None = None


class BookChange(BaseModel):
    """Leave one out to keep it."""

    # How many pages their own copy has. `null` brings back the number that we know
    pages: Page | None = None
    hidden_from_friends: bool = False


class BookResponse(BaseModel):
    """A book in the reader's journal."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    author: str
    cover_url: CoverShown
    catalogue_id: str | None
    # From the newest entry that has one, so the app can suggest the next
    last_chapter: str | None
    # For the bar, from the newest entry that says how far they are: its page out of all pages, or
    # the share that they said
    percent: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    # Our suggestion from the story, if it is further than the bar. It counts only if they agree
    at_least: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    # Where they stopped, if that entry has a page
    page: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    # Of their own copy, or else the middle one of all editions. Empty if nobody knows
    pages: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    last_read_at: datetime | None
    entry_count: int
    hidden_from_friends: Annotated[bool, Field(json_schema_extra=without_default)] = False
