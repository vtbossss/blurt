"""Turning a recording into text."""

from app.clients.sarvam import Sarvam, Transcript
from app.core.errors import ApiError


async def transcribe(sarvam: Sarvam, audio: bytes, content_type: str) -> Transcript:
    if not audio:
        raise ApiError(422, "audio_unreadable", "That recording is empty.")
    transcript = await sarvam.transcribe(audio, content_type)
    if not transcript.text:
        raise ApiError(422, "no_speech", "We couldn't hear you.")
    return transcript
