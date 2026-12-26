import re
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

# For a title or an author. Some titles in the catalogue are very long
MAX_LETTERS = 500


def _on_one_line(text: str) -> str:
    """Without line breaks, double spaces or characters the database cannot save."""
    line = " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", text).split())
    if not line:
        raise ValueError("There is nothing in it")
    return line


Line = Annotated[
    str, StringConstraints(min_length=1, max_length=MAX_LETTERS), AfterValidator(_on_one_line)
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
    """Send a match as it is. For a book added by hand, send only the title and the author."""

    title: Line
    author: Line
    cover_url: CoverUrl | None = None
    catalogue_id: CatalogueId | None = None


class BookResponse(BaseModel):
    """A book in the reader's journal."""

    # Every field is always sent, so the app's types should not call any of them optional
    model_config = ConfigDict(
        from_attributes=True, json_schema_serialization_defaults_required=True
    )

    id: UUID
    title: str
    author: str
    cover_url: str | None
    catalogue_id: str | None
    # These two come from the book's entries, so they stay like this until we save entries
    last_chapter: str | None = None
    last_read_at: datetime | None
    entry_count: int = 0
