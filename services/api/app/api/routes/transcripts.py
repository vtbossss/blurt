from fastapi import APIRouter, Request, UploadFile

from app.api.reader import CurrentReader
from app.core.errors import ApiError
from app.schemas.transcripts import TranscriptResponse
from app.services import transcripts

# 30 seconds is under 6 MB, even as an uncompressed stereo WAV
MAX_BYTES = 10 * 1024 * 1024

router = APIRouter(prefix="/v1")


@router.post("/transcripts")
async def create_transcript(
    request: Request, _: CurrentReader, audio: UploadFile
) -> TranscriptResponse:
    """Turn a recording of up to 30 seconds into text. The recording is not saved."""
    if audio.size is None or audio.size > MAX_BYTES:
        raise ApiError(413, "audio_too_long", "Keep recordings under 30 seconds for now.")
    # Browsers add details such as "audio/webm;codecs=opus". Sarvam lists only the first part
    content_type = (audio.content_type or "application/octet-stream").partition(";")[0]
    transcript = await transcripts.transcribe(
        request.app.state.sarvam, await audio.read(), content_type
    )
    return TranscriptResponse.model_validate(transcript)
