from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator

from app.schemas.readers import Language

Scope = Literal["recent", "whole_book", "session"]
FeedbackReason = Literal["too_formal", "odd_voice", "not_what_i_said"]


class RecapRequest(BaseModel):
    scope: Scope = "recent"
    entry_id: UUID | None = Field(
        default=None, description="Any entry of the session to hear. Only with `session`"
    )

    @model_validator(mode="after")
    def says_which_session(self) -> Self:
        if (self.scope == "session") != (self.entry_id is not None):
            raise ValueError("entry_id goes with the scope session, and only with that one")
        return self


class RecapFeedbackRequest(BaseModel):
    reason: FeedbackReason


class RecapResponse(BaseModel):
    """What the reader said last time, in one session, or in the whole book so far."""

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
