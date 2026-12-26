from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict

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


class NewReaderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reader_id: UUID
    token: str


class SettingsResponse(BaseModel):
    """`null` means automatic: we follow the language the reader speaks."""

    model_config = ConfigDict(from_attributes=True)

    language: Language | None
    script: Script | None


class SettingsChange(BaseModel):
    """Leave a setting out to keep it. Send `null` to go back to automatic."""

    language: Language | None = None
    script: Script | None = None
