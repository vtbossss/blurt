from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.address import Address
from app.api.reader import CurrentReader, KnownReaderId
from app.core import usage
from app.core.errors import ApiError, not_found
from app.repositories.books import SharedBook
from app.schemas.blurts import BlurtResponse, GoneResponse, NewBlurt, NewReport, WindowResponse
from app.services import blurts
from app.services.blurts import Window
from app.services.covers import Covers
from app.services.limits import BlurtLimits


async def _window(request: Request) -> Window:
    """Not found while it is switched off, as if it did not exist."""
    if not request.app.state.blurts_open:
        raise not_found()
    window: Window = request.app.state.window
    await window.refresh()
    return window


OpenWindow = Annotated[Window, Depends(_window)]

router = APIRouter(prefix="/v1/blurts")


@router.get("")
async def list_blurts(
    window: OpenWindow,
    reader_id: KnownReaderId,
    after: Annotated[str | None, Query(max_length=50)] = None,
    before: UUID | None = None,
) -> WindowResponse:
    """What people say about books, newest first.

    With `after`, only what is new or changed since the answer with that `newest`. With `before`,
    the ones that are older than that blurt, for scrolling down. With neither, the newest.
    """
    if after is not None and before is not None:
        raise ApiError(422, "invalid_input", "Send after or before, not both.")
    if after is not None:
        # Opening the window counts on the dashboard, and staying there does not
        usage.current().routine = True
        view = window.since(reader_id, after)
    elif before is not None:
        view = window.older(reader_id, before)
    else:
        view = window.newest(reader_id)
    return WindowResponse.model_validate(view)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": BlurtResponse, "description": "Already posted"}},
)
async def post_blurt(
    request: Request,
    response: Response,
    window: OpenWindow,
    reader: CurrentReader,
    address: Address,
    blurt: NewBlurt,
) -> BlurtResponse:
    """Say one short thought about a book. Everyone can read it, with a made-up name.

    We check it first. A rude one, one with private details or a link, and one that is not about a
    book each have their own error code. If we cannot check it, it is not posted.

    `client_id` is the app's own random name for it. Sending the same one again gives back the same
    blurt with status 200, so trying again is always safe.
    """
    state = request.app.state
    posted, is_new = await blurts.post(
        window,
        state.sarvam,
        state.sessions,
        state.blurt_limits,
        reader.id,
        address,
        client_id=blurt.client_id,
        book=SharedBook(**blurt.book.model_dump()),
        text=blurt.text,
    )
    if not is_new:
        response.status_code = status.HTTP_200_OK
    covers: Covers = state.covers
    covers.get_ready([posted.book.cover_url])
    return BlurtResponse.model_validate(posted)


@router.delete("/{blurt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_blurt(window: OpenWindow, reader: CurrentReader, blurt_id: UUID) -> None:
    """Delete one of their own. For everyone else, it is gone the next time their app asks."""
    await window.remove(reader.id, blurt_id)


@router.post("/{blurt_id}/felt", status_code=status.HTTP_204_NO_CONTENT)
async def feel_blurt(window: OpenWindow, reader: CurrentReader, blurt_id: UUID) -> None:
    """ "Felt this too". It counts once for each person, so sending it twice is fine."""
    await window.feel(reader.id, blurt_id, too=True)


@router.delete("/{blurt_id}/felt", status_code=status.HTTP_204_NO_CONTENT)
async def unfeel_blurt(window: OpenWindow, reader: CurrentReader, blurt_id: UUID) -> None:
    """Take "felt this too" back."""
    await window.feel(reader.id, blurt_id, too=False)


@router.post("/{blurt_id}/reports", status_code=status.HTTP_204_NO_CONTENT)
async def report_blurt(
    request: Request,
    window: OpenWindow,
    reader: CurrentReader,
    address: Address,
    blurt_id: UUID,
    report: NewReport,
) -> None:
    """Say that a blurt should not be there. They do not see it again.

    After three reports from different people, it is gone for everyone until one of us has looked.
    """
    limits: BlurtLimits = request.app.state.blurt_limits
    limits.take_report(address)
    await window.report(reader.id, blurt_id, report.reason)


@router.post("/{blurt_id}/hide-person")
async def hide_person(window: OpenWindow, reader: CurrentReader, blurt_id: UUID) -> GoneResponse:
    """Hide everything of the person who wrote this, now and later. They never know."""
    return GoneResponse(gone=await window.hide_person(reader.id, blurt_id))
