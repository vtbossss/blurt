from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, Request, Response, UploadFile, status

from app.api.address import Address
from app.api.reader import CurrentReader
from app.api.recording import read_recording
from app.core.errors import ApiError
from app.schemas.entries import Chapter, ClientId, EntryChange, EntryResponse, Typed
from app.schemas.new_fields import without_default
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
    address: Address,
    book_id: UUID,
    client_id: Annotated[ClientId, Form()],
    audio: UploadFile | None = None,
    text: Annotated[Typed | None, Form()] = None,
    chapter: Annotated[Chapter, Form()] = "",
    new_session: Annotated[bool, Form(json_schema_extra=without_default)] = False,
) -> EntryResponse:
    """Turn a recording, or `text` that someone typed, into a journal entry. Send one of the two.
    A recording itself is not saved.

    `client_id` is the app's own random name for it. Sending the same one again gives
    back the same entry with status 200, so trying again is always safe.

    `new_session` is for "New journal": this entry then begins a reading session of its own, also
    right after the last one.

    If only the takeaways fail, the entry is still saved, with an empty list.
    """
    said: bytes | str
    if audio and text is None:
        said = await read_recording(request, audio)
    elif text and audio is None:
        said = text
    else:
        raise ApiError(422, "invalid_input", "Send a recording or some text, but not both.")
    state = request.app.state
    entry, is_new = await entries.add(
        state.sarvam,
        state.sessions,
        state.speech_limits,
        state.recordings,
        reader.id,
        address,
        book_id,
        client_id=client_id,
        chapter=chapter,
        said=said,
        max_seconds=state.max_recording_seconds,
        script=reader.script,
        new_session=new_session,
    )
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return EntryResponse.model_validate(entry)


@router.get("/books/{book_id}/entries")
async def list_entries(
    request: Request, reader: CurrentReader, book_id: UUID
) -> list[EntryResponse]:
    """Everything the reader said about one book, newest first."""
    found = await entries.find_all(request.app.state.sessions, reader.id, book_id)
    return [EntryResponse.model_validate(entry) for entry in found]


@router.patch("/entries/{entry_id}")
async def change_entry(
    request: Request, reader: CurrentReader, entry_id: UUID, change: EntryChange
) -> EntryResponse:
    """Correct the takeaways or the chapter, or save the page where they stopped. What the reader
    said stays as it was."""
    changes = change.model_dump(exclude_none=True)
    # `null` takes one of these away. A new page or share also takes the place of the others
    places = {"page", "percent", "at_least"}
    given = {name: getattr(change, name) for name in change.model_fields_set & places}
    changes |= dict.fromkeys(places) | given if any(given.values()) else given
    changed = await entries.change(request.app.state.sessions, reader.id, entry_id, changes)
    return EntryResponse.model_validate(changed)


@router.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_entry(request: Request, reader: CurrentReader, entry_id: UUID) -> None:
    """Delete an entry for good."""
    await entries.remove(request.app.state.sessions, reader.id, entry_id)
