from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict

from app.schemas.books import NewBook
from app.schemas.entries import ClientId
from app.schemas.friends import SharedBook
from app.schemas.text import at_most, something_on_one_line

BlurtText = Annotated[str, AfterValidator(something_on_one_line), AfterValidator(at_most(200))]


class NewBlurt(BaseModel):
    """`book` is the same as for `POST /v1/books`, and need not be on the reader's shelf."""

    client_id: ClientId
    book: NewBook
    text: BlurtText


class NewReport(BaseModel):
    reason: Literal["rude", "spoiler", "private", "other"]


class GoneResponse(BaseModel):
    """The IDs to take off the screen."""

    gone: list[UUID]


class BlurtResponse(BaseModel):
    """One thought about a book. `name` and `picture` are made up, and `mine` is all it says about
    who wrote it. The app covers a `spoiler` until a tap."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    picture: str
    book: SharedBook
    text: str
    language: str | None
    spoiler: bool
    felt: int
    felt_by_me: bool
    mine: bool
    created_at: datetime


class TrendingBook(BaseModel):
    """`people` is how many different ones talk about it."""

    model_config = ConfigDict(from_attributes=True)

    book: SharedBook
    people: int


class Trending(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    blurts: list[BlurtResponse]
    books: list[TrendingBook]


class WindowResponse(BaseModel):
    """What to show, and what to take off the screen. Ask again after `ask_again_in` seconds, with
    `newest` as `after`."""

    model_config = ConfigDict(from_attributes=True)

    blurts: list[BlurtResponse]
    gone: list[UUID]
    newest: str
    start_again: bool
    trending: Trending | None
    ask_again_in: int
