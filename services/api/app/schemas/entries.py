from datetime import datetime
from typing import Annotated, Literal, get_args
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, computed_field

from app.schemas.books import Page, Percent
from app.schemas.new_fields import without_default
from app.schemas.readers import Language
from app.schemas.text import (
    at_most,
    on_one_line,
    something_on_many_lines,
    something_on_one_line,
)

# Agreed in docs/api-contract.md. Change it there first
Mood = Literal["tense", "sad", "happy", "romantic", "funny", "calm", "curious", "neutral"]

# Text, so "4", "Prologue" and "Part 2" all work
Chapter = Annotated[str, StringConstraints(max_length=100), AfterValidator(on_one_line)]
ClientId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
# About 500 words. People think while they type, and this is still their own thoughts and not a
# whole chapter that they pasted
Typed = Annotated[str, AfterValidator(something_on_many_lines), AfterValidator(at_most(3000))]
Takeaway = Annotated[str, StringConstraints(max_length=1000), AfterValidator(something_on_one_line)]


class EntryChange(BaseModel):
    """Leave one out to keep it. `takeaways` replaces the whole list, so it can also be empty."""

    takeaways: Annotated[list[Takeaway], Field(max_length=50)] | None = None
    chapter: Chapter | None = None
    # Where they stopped. `null` takes it away again
    page: Page | None = None
    # How much of the book, for "halfway" or "finished". `null` takes it away again
    percent: Percent | None = None
    # Only `null`, to say no to our suggestion. To say yes, send it as `percent`
    at_least: None = None


class EntryResponse(BaseModel):
    """What a reader said once about a book."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    book_id: UUID
    client_id: str
    chapter: str
    page: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    percent: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    at_least: Annotated[int | None, Field(json_schema_extra=without_default)] = None
    language: str | None
    mood: Mood
    has_idea: Annotated[bool, Field(json_schema_extra=without_default)] = False
    transcript: str
    transcript_shown: str
    takeaways: list[str]
    typed: Annotated[bool, Field(json_schema_extra=without_default)] = False
    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def recap_available(self) -> bool:
        """Saaras hears more languages than Bulbul can speak."""
        return self.language in get_args(Language)
