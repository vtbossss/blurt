from fastapi import APIRouter, Request, UploadFile

from app.api.reader import CurrentReader
from app.api.recording import read_recording
from app.schemas.transcripts import TranscriptResponse
from app.services import transcripts

router = APIRouter(prefix="/v1")


@router.post("/transcripts")
async def create_transcript(
    request: Request, reader: CurrentReader, audio: UploadFile
) -> TranscriptResponse:
    """Turn a recording into text. The recording is not saved."""
    state = request.app.state
    transcript = await transcripts.transcribe(
        state.sarvam,
        state.sessions,
        state.speech_limits,
        reader.id,
        await read_recording(request, audio),
        state.max_recording_seconds,
        # Nothing is remembered here. Entries do that
        heard={},
    )
    return TranscriptResponse.model_validate(transcript)
