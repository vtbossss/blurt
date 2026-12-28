from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.new_fields import without_default

# The 10 languages Bulbul speaks, plus English. See docs/decisions/0003-voice-and-language.md
Language = Literal[
    "bn-IN",
    "en-IN",
    "gu-IN",
    "hi-IN",
    "kn-IN",
    "ml-IN",
    "mr-IN",
    "od-IN",
    "pa-IN",
    "ta-IN",
    "te-IN",
]
Script = Literal["native", "latin"]
Voice = Literal["woman", "man"]


class NewReaderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reader_id: UUID
    token: str


class SettingsResponse(BaseModel):
    """`null` means automatic: we follow the language the reader speaks, and a woman speaks the
    recap."""

    model_config = ConfigDict(from_attributes=True)

    language: Language | None
    script: Script | None
    voice: Annotated[Voice | None, Field(json_schema_extra=without_default)] = None


class SettingsChange(BaseModel):
    """Leave a setting out to keep it. Send `null` to go back to automatic."""

    language: Language | None = None
    script: Script | None = None
    voice: Voice | None = None
