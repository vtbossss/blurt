from uuid import UUID

from fastapi import APIRouter, Request, Response, status

from app.api.address import Address
from app.api.reader import CurrentReader
from app.schemas.recaps import RecapFeedbackRequest, RecapRequest, RecapResponse
from app.services import saved_recaps
from app.services.recap_feedback import FeedbackBox
from app.services.saved_recaps import RecapMaker

router = APIRouter(prefix="/v1")
MP3 = "audio/mpeg"


@router.post(
    "/books/{book_id}/recaps",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": RecapResponse, "description": "Already saved"}},
)
async def open_recap(
    request: Request,
    response: Response,
    reader: CurrentReader,
    address: Address,
    book_id: UUID,
    wanted: RecapRequest,
) -> RecapResponse:
    """Get the recap to play when someone opens their book.

    A new one, with status 201, only if they said something new since the last. That takes a few
    seconds. Otherwise the saved one, with status 200, straight away and for free.

    `recent` is about the last time they read, up to about 35 seconds. `whole_book` tells their
    journey so far, up to about 55 seconds. `session` tells the one session that `entry_id` is in,
    up to about 55 seconds too. If another recap tells the same already, you get that one, with its
    own `scope`.

    If we cannot make a new one now, such as after the daily limit, this gives the last one.
    """
    maker: RecapMaker = request.app.state.recap_maker
    recap, is_new = await maker.open(reader, address, book_id, wanted.scope, wanted.entry_id)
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


@router.post("/recaps/{recap_id}/feedback", status_code=status.HTTP_204_NO_CONTENT)
async def tell_us_about_a_recap(
    request: Request, reader: CurrentReader, recap_id: UUID, answer: RecapFeedbackRequest
) -> None:
    """Say what did not sound right. Only the first answer for each recap counts.

    We save the reason, the language, the voice, the mood and the day. Never who answered, or what
    the recap said.
    """
    box: FeedbackBox = request.app.state.feedback_box
    await box.add(reader.id, recap_id, answer.reason)
