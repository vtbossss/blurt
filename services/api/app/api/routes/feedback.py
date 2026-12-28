from fastapi import APIRouter, Request, status

from app.api.reader import CurrentReader
from app.schemas.feedback import FeedbackRequest
from app.services.app_feedback import SuggestionBox

router = APIRouter(prefix="/v1/feedback")


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def tell_us_about_blurt(
    request: Request, reader: CurrentReader, answer: FeedbackRequest
) -> None:
    """Say what you think of Blurt: a tap, some words, or both.

    We save the answer and the day. Never who it was, so we cannot reply, and `DELETE /v1/me` does
    not delete it. We read every answer, and delete it after 90 days.
    """
    box: SuggestionBox = request.app.state.suggestion_box
    await box.add(reader.id, answer)
