from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, Request, UploadFile

from app.api.address import Address
from app.api.reader import CurrentReader
from app.schemas.checks import CheckRequest, CheckResponse, PageLanguage
from app.services import checks, photos

router = APIRouter(prefix="/v1")


@router.post("/books/{book_id}/checks")
async def check_with_the_book(
    request: Request, reader: CurrentReader, address: Address, book_id: UUID, wanted: CheckRequest
) -> CheckResponse:
    """See what the book says about one entry, or about everything they said. For a book that we do
    not know, it gives a question from their own journal.

    Only when they ask for it. Nothing of it is saved.
    """
    state = request.app.state
    found = await checks.check(
        state.sarvam,
        state.sessions,
        state.check_limits,
        state.photo_limits,
        state.idea_writer,
        reader,
        address,
        book_id,
        wanted.entry_id,
    )
    return CheckResponse.model_validate(found)


@router.post("/books/{book_id}/checks/photo")
async def check_with_a_photo(
    request: Request,
    reader: CurrentReader,
    address: Address,
    book_id: UUID,
    photo: UploadFile,
    language: Annotated[PageLanguage | None, Form()] = None,
) -> CheckResponse:
    """Compare a photo of a page, such as a chapter summary, with what they said about the book.

    A JPEG, PNG or WebP. We never save it. It can take up to a minute.
    """
    if photo.size is None or photo.size > photos.MAX_BYTES:
        raise photos.too_large()
    state = request.app.state
    found = await checks.check_photo(
        state.sarvam,
        state.sessions,
        state.photo_limits,
        state.idea_writer,
        reader,
        address,
        book_id,
        await photo.read(),
        language,
    )
    return CheckResponse.model_validate(found)
