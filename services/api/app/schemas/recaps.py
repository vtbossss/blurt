from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.schemas.readers import Language


class RecapRequest(BaseModel):
    # `whole_book` comes later
    scope: Literal["recent"] = "recent"


class RecapResponse(BaseModel):
    """What the reader said last time, to hear before they read on."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    book_id: UUID
    scope: Literal["recent"]
    language: Language
    text_shown: str
    seconds: float = Field(description="How long the sound is")

    @computed_field  # type: ignore[prop-decorator]
    @property
    def audio_url(self) -> str:
        """Where the sound is, on the same address as the API. It needs the token too."""
        return f"/v1/recaps/{self.id}/audio"
