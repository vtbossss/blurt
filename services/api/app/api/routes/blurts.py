from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.api.reader import CurrentReader
from app.core.errors import ApiError, not_found
from app.repositories.books import SharedBook
from app.schemas.blurts import BlurtResponse, NewBlurt, WindowResponse
from app.services.blurts import Window


async def _window(request: Request) -> Window:
    """Not found while it is switched off, as if it did not exist."""
    if not request.app.state.blurts_open:
        raise not_found()
    window: Window = request.app.state.window
    await window.load()
    return window


OpenWindow = Annotated[Window, Depends(_window)]

router = APIRouter(prefix="/v1/blurts")


@router.get("")
async def list_blurts(
    window: OpenWindow,
    reader: CurrentReader,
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
        view = window.since(reader.id, after)
    elif before is not None:
        view = window.older(reader.id, before)
    else:
        view = window.newest(reader.id)
    return WindowResponse.model_validate(view)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": BlurtResponse, "description": "Already posted"}},
)
async def post_blurt(
    response: Response, window: OpenWindow, reader: CurrentReader, blurt: NewBlurt
) -> BlurtResponse:
    """Say one short thought about a book. Everyone can read it, with a made-up name.

    `client_id` is the app's own random name for it. Sending the same one again gives back the same
    blurt with status 200, so trying again is always safe.
    """
    posted, is_new = await window.post(
        reader.id,
        client_id=blurt.client_id,
        book=SharedBook(**blurt.book.model_dump()),
        text=blurt.text,
    )
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return BlurtResponse.model_validate(posted)


@router.delete("/{blurt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_blurt(window: OpenWindow, reader: CurrentReader, blurt_id: UUID) -> None:
    """Delete one of their own. For everyone else, it is gone the next time their app asks."""
    await window.remove(reader.id, blurt_id)
