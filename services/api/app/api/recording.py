"""Takes a recording from a request."""

from fastapi import Request, UploadFile

from app.services.audio import too_long

# Phones and browsers make about 1 MB a minute, so this leaves plenty of room
MAX_BYTES = 10 * 1024 * 1024


async def read_recording(request: Request, audio: UploadFile) -> bytes:
    if audio.size is None or audio.size > MAX_BYTES:
        raise too_long(request.app.state.max_recording_seconds)
    return await audio.read()
