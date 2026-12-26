from fastapi import APIRouter, Request, UploadFile

from app.api.reader import CurrentReader
from app.schemas.transcripts import TranscriptResponse
from app.services import transcripts
from app.services.audio import too_long

# Phones and browsers make about 1 MB a minute, so this leaves plenty of room
MAX_BYTES = 10 * 1024 * 1024

router = APIRouter(prefix="/v1")


@router.post("/transcripts")
async def create_transcript(
    request: Request, _: CurrentReader, audio: UploadFile
) -> TranscriptResponse:
    """Turn a recording into text. The recording is not saved."""
    max_seconds: int = request.app.state.max_recording_seconds
    if audio.size is None or audio.size > MAX_BYTES:
        raise too_long(max_seconds)
    transcript = await transcripts.transcribe(
        request.app.state.sarvam, await audio.read(), max_seconds
    )
    return TranscriptResponse.model_validate(transcript)
