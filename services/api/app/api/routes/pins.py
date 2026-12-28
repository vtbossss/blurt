from uuid import UUID

from fastapi import APIRouter, Request, Response, status

from app.api.reader import CurrentReader
from app.schemas.pins import NewPin, PinChange, PinResponse
from app.services import pins

router = APIRouter(prefix="/v1/pins")


@router.get("")
async def list_pins(request: Request, reader: CurrentReader) -> list[PinResponse]:
    """The phrases on the reader's own page, newest first."""
    found = await pins.find_all(request.app.state.sessions, reader.id)
    return [PinResponse.model_validate(pin) for pin in found]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": PinResponse, "description": "Already saved"}},
)
async def add_pin(
    request: Request, response: Response, reader: CurrentReader, pin: NewPin
) -> PinResponse:
    """Pin a phrase that they typed, or one from their journal.

    `client_id` is the app's own random name for the pin. Sending the same one again gives back the
    same pin with status 200, so trying again is always safe.
    """
    saved, is_new = await pins.add(request.app.state.sessions, reader.id, **pin.model_dump())
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return PinResponse.model_validate(saved)


@router.patch("/{pin_id}")
async def change_pin(
    request: Request, reader: CurrentReader, pin_id: UUID, change: PinChange
) -> PinResponse:
    """Change the words. The book and the entry stay."""
    changed = await pins.change(request.app.state.sessions, reader.id, pin_id, change.text)
    return PinResponse.model_validate(changed)


@router.delete("/{pin_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pin(request: Request, reader: CurrentReader, pin_id: UUID) -> None:
    """Take a phrase away. The journal entry it came from stays."""
    await pins.remove(request.app.state.sessions, reader.id, pin_id)
