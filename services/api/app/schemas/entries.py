from datetime import datetime
from typing import Annotated, Literal, get_args
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints, computed_field

from app.schemas.readers import Language
from app.schemas.text import on_one_line

# Agreed in docs/api-contract.md. Change it there first
Mood = Literal["tense", "sad", "happy", "romantic", "funny", "calm", "curious", "neutral"]

# Text, so "4", "Prologue" and "Part 2" all work
Chapter = Annotated[str, StringConstraints(max_length=100), AfterValidator(on_one_line)]
ClientId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


class EntryResponse(BaseModel):
    """What a reader said once about a book."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    book_id: UUID
    client_id: str
    chapter: str
    language: str | None
    mood: Mood
    transcript: str
    transcript_shown: str
    takeaways: list[str]
    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def recap_available(self) -> bool:
        """Saaras hears more languages than Bulbul can speak."""
        return self.language in get_args(Language)
