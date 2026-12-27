from uuid import UUID

from fastapi import APIRouter, Request, Response, status

from app.api.reader import CurrentReader
from app.schemas.recaps import RecapRequest, RecapResponse
from app.services import saved_recaps
from app.services.saved_recaps import RecapMaker

router = APIRouter(prefix="/v1")
MP3 = "audio/mpeg"


@router.post(
    "/books/{book_id}/recaps",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": RecapResponse, "description": "Already saved"}},
)
async def open_recap(
    request: Request, response: Response, reader: CurrentReader, book_id: UUID, wanted: RecapRequest
) -> RecapResponse:
    """Get the recap to play when someone opens their book.

    A new one, with status 201, only if they said something new since the last. That takes a few
    seconds. Otherwise the saved one, with status 200, straight away and for free.

    `recent` is about the last time they read, up to about 30 seconds. `whole_book` tells their
    journey so far, up to about 45 seconds.

    If we cannot make a new one now, such as after the daily limit, this gives the last one.
    """
    maker: RecapMaker = request.app.state.recap_maker
    recap, is_new = await maker.open(reader, book_id, wanted.scope)
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return RecapResponse.model_validate(recap)


@router.get(
    "/recaps/{recap_id}/audio",
    response_class=Response,
    responses={
        status.HTTP_200_OK: {
            "content": {MP3: {"schema": {"type": "string", "format": "binary"}}},
            "description": "The sound, as an MP3",
        }
    },
)
async def play_recap(request: Request, reader: CurrentReader, recap_id: UUID) -> Response:
    """The sound of a recap. It never changes, so the app can keep it."""
    sound = await saved_recaps.find_audio(request.app.state.sessions, reader.id, recap_id)
    # Only the reader's own device may keep it, never a server in between
    headers = {"Cache-Control": "private, max-age=86400, immutable"}
    return Response(sound, media_type=MP3, headers=headers)
