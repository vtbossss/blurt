from typing import Annotated

from fastapi import APIRouter, Query, Request

from app.api.reader import CurrentReader
from app.schemas.books import BookMatch
from app.services.book_search import BookSearch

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
    return [BookMatch.model_validate(book) for book in await book_search.search(q)]
