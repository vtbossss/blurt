from typing import Annotated

from fastapi import APIRouter, Path, Request, Response, status
from fastapi.responses import FileResponse, RedirectResponse

from app.api.address import Address
from app.api.speed import Speed
from app.clients.open_library import COVER_URL
from app.services.covers import Covers
from app.services.limits import place

router = APIRouter(prefix="/v1/covers")
JPEG = "image/jpeg"


@router.get(
    "/{number}.jpg",
    response_class=Response,
    responses={
        status.HTTP_200_OK: {
            "content": {JPEG: {"schema": {"type": "string", "format": "binary"}}},
            "description": "The cover",
        },
        status.HTTP_302_FOUND: {"description": "We have no copy, so Open Library shows it"},
    },
)
async def show_cover(
    request: Request, address: Address, number: Annotated[int, Path(ge=1, lt=10**12)]
) -> Response:
    """A book's cover. The app does not build this address, it gets it as `cover_url`.

    It needs no token, because pictures cannot send one, and covers are public.
    """
    covers: Covers = request.app.state.covers
    speed: Speed = request.app.state.speed
    found = covers.find(number)
    if found is None and not speed.wait(place(address), recording=False):
        found = await covers.get(number)
    if found is None:
        return RedirectResponse(
            COVER_URL.format(number), status.HTTP_302_FOUND, {"Cache-Control": "no-store"}
        )
    # The picture of a number never changes
    headers = {"Cache-Control": "public, max-age=31536000, immutable"}
    return FileResponse(found, media_type=JPEG, headers=headers)
