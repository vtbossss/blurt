from fastapi import APIRouter, Request, status

from app.api.address import Address
from app.api.reader import CurrentReader
from app.schemas.readers import NewReaderResponse, SettingsChange, SettingsResponse
from app.services import readers

router = APIRouter(prefix="/v1")


@router.post("/readers", status_code=status.HTTP_201_CREATED)
async def create_reader(request: Request, address: Address) -> NewReaderResponse:
    """Start as a guest. The token is shown only this once, so the app must keep it."""
    state = request.app.state
    reader = await readers.create(state.sessions, state.new_guests, address)
    return NewReaderResponse.model_validate(reader)


@router.get("/me")
async def get_settings(reader: CurrentReader) -> SettingsResponse:
    """The reader's settings. `null` means automatic, which is how everyone starts."""
    return SettingsResponse.model_validate(reader)


@router.patch("/me")
async def change_settings(
    request: Request, reader: CurrentReader, change: SettingsChange
) -> SettingsResponse:
    """Change any of the settings. Leave one out to keep it, or send `null` for automatic.

    A new `voice` also speaks the recaps they already have, the next time they open each one.
    """
    changed = await readers.change_settings(
        request.app.state.sessions, reader, change.model_dump(exclude_unset=True)
    )
    return SettingsResponse.model_validate(changed)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reader(request: Request, reader: CurrentReader) -> None:
    """Delete the reader and everything of theirs, for good: books, entries, recaps and settings.

    The token stops working at once. To go on, the app starts as a new guest.
    """
    state = request.app.state
    await readers.remove(
        state.sessions, state.known_readers, state.recordings, state.window, reader.id
    )
