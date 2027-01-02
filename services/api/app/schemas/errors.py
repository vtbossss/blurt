from typing import Literal

from pydantic import BaseModel

# Agreed in docs/api-contract.md. Change it there first.
ErrorCode = Literal[
    "unauthorized",
    "not_found",
    "invalid_input",
    "audio_too_long",
    "audio_unreadable",
    "photo_too_large",
    "photo_unreadable",
    "no_speech",
    "language_not_supported",
    "nothing_to_recap",
    "daily_limit",
    "name_needed",
    "circle_full",
    "blurt_rude",
    "blurt_private",
    "blurt_off_topic",
    "code_wrong",
    "email_unavailable",
    "sarvam_unavailable",
    "search_unavailable",
    "server_error",
]


class ErrorDetail(BaseModel):
    code: ErrorCode
    message: str
    retry: bool


class ErrorResponse(BaseModel):
    error: ErrorDetail
