from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.schemas.readers import Language

Scope = Literal["recent", "whole_book"]
FeedbackReason = Literal["too_formal", "odd_voice", "not_what_i_said"]


class RecapRequest(BaseModel):
    scope: Scope = "recent"


class RecapFeedbackRequest(BaseModel):
    reason: FeedbackReason


class RecapResponse(BaseModel):
    """What the reader said last time, or in the whole book so far, to hear before they read on."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    book_id: UUID
    scope: Scope
    language: Language
    text_shown: str
    seconds: float = Field(description="How long the sound is")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def audio_url(self) -> str:
        """Where the sound is, on the same address as the API. It needs the token too."""
        return f"/v1/recaps/{self.id}/audio"
