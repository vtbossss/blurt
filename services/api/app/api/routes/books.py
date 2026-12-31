from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response, status

from app.api.reader import CurrentReader
from app.schemas.books import BookChange, BookMatch, BookResponse, NewBook
from app.services import books, popular_books
from app.services.blurts import Window
from app.services.book_search import BookSearch
from app.services.covers import Covers

router = APIRouter(prefix="/v1/books")


@router.get("/search")
async def search_books(
    request: Request, _: CurrentReader, q: Annotated[str, Query(min_length=1, max_length=200)]
) -> list[BookMatch]:
    """Find a book by title, author or both, best match first.

    The list is empty if nothing matches, and also if the catalogue is slow or down, so always
    offer adding the book by hand.
    """
    book_search: BookSearch = request.app.state.book_search
    covers: Covers = request.app.state.covers
    found = await book_search.search(q, request.is_disconnected)
    covers.get_ready(book.cover_url for book in found)
    return [BookMatch.model_validate(book) for book in found]


@router.get("/popular")
async def list_popular_books(request: Request, _: CurrentReader) -> list[BookMatch]:
    """Books for someone who does not know where to start: first those that people talk about in
    Blurts, and then well-known ones.

    Send one to `POST /v1/books` as it is.
    """
    covers: Covers = request.app.state.covers
    window: Window = request.app.state.window
    talked_about = []
    if request.app.state.blurts_open:
        await window.refresh()
        talked_about = [one.book for one in window.talked_about()]
    found = popular_books.find_all(talked_about)
    covers.get_ready(book.cover_url for book in found)
    return [BookMatch.model_validate(book) for book in found]


@router.get("")
async def list_books(request: Request, reader: CurrentReader) -> list[BookResponse]:
    """The reader's books, last read first. A book with no entries counts from when it was added."""
    found = await books.find_all(request.app.state.sessions, reader.id)
    return [BookResponse.model_validate(book) for book in found]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": BookResponse, "description": "Already saved"}},
)
async def add_book(
    request: Request, response: Response, reader: CurrentReader, book: NewBook
) -> BookResponse:
    """Add a book from a search, or by hand with only a title and an author.

    If the reader already has it, they get that one back with status 200, and nothing changes.
    """
    saved, is_new = await books.add(request.app.state.sessions, reader.id, **book.model_dump())
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return BookResponse.model_validate(saved)


@router.patch("/{book_id}")
async def change_book(
    request: Request, reader: CurrentReader, book_id: UUID, change: BookChange
) -> BookResponse:
    """Say how many pages their copy has, or hide a book from friends. It works at once."""
    changed = await books.change(
        request.app.state.sessions, reader.id, book_id, change.model_dump(exclude_unset=True)
    )
    return BookResponse.model_validate(changed)
