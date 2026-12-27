from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, Request, Response, UploadFile, status

from app.api.reader import CurrentReader
from app.api.recording import read_recording
from app.schemas.entries import Chapter, ClientId, EntryResponse
from app.services import entries

router = APIRouter(prefix="/v1")


@router.post(
    "/books/{book_id}/entries",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": EntryResponse, "description": "Already saved"}},
)
async def add_entry(
    request: Request,
    response: Response,
    reader: CurrentReader,
    book_id: UUID,
    audio: UploadFile,
    client_id: Annotated[ClientId, Form()],
    chapter: Annotated[Chapter, Form()] = "",
) -> EntryResponse:
    """Turn a recording into a journal entry. The recording itself is not saved.

    `client_id` is the app's own random name for the recording. Sending the same one again gives
    back the same entry with status 200, so trying again is always safe.

    If only the takeaways fail, the entry is still saved, with an empty list.
    """
    state = request.app.state
    entry, is_new = await entries.add(
        state.sarvam,
        state.sessions,
        state.speech_limits,
        state.recordings,
        reader.id,
        book_id,
        client_id=client_id,
        chapter=chapter,
        recording=await read_recording(request, audio),
        max_seconds=state.max_recording_seconds,
    )
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return EntryResponse.model_validate(entry)
