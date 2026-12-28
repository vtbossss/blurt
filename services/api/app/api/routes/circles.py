from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request, Response, status

from app.api.reader import CurrentReader
from app.repositories.books import SharedBook
from app.schemas.circles import (
    CircleChange,
    CircleResponse,
    NewCircle,
    NewThoughts,
    ThoughtChange,
)
from app.services import circles

router = APIRouter(prefix="/v1/circles")


@router.get("")
async def list_circles(request: Request, reader: CurrentReader) -> list[CircleResponse]:
    """The reader's circles, the one with the newest thought first."""
    found = await circles.find_all(request.app.state.sessions, reader.id)
    return [CircleResponse.model_validate(circle) for circle in found]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={status.HTTP_200_OK: {"model": CircleResponse, "description": "Already there"}},
)
async def start_circle(
    request: Request, response: Response, reader: CurrentReader, new: NewCircle
) -> CircleResponse:
    """Read one book with 1 to 4 friends. They are in it at once, and can leave.

    The same people with the same book get the circle they have, with status 200.
    """
    circle, is_new = await circles.start(
        request.app.state.sessions,
        reader.id,
        new.member_ids,
        SharedBook(**new.book.model_dump()),
        new.name,
    )
    if not is_new:
        response.status_code = status.HTTP_200_OK
    return CircleResponse.model_validate(circle)


@router.patch("/{circle_id}")
async def rename_circle(
    request: Request, reader: CurrentReader, circle_id: UUID, change: CircleChange
) -> CircleResponse:
    """Any member can. A circle of two has no name."""
    circle = await circles.rename(request.app.state.sessions, reader.id, circle_id, change.name)
    return CircleResponse.model_validate(circle)


@router.delete("/{circle_id}/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    request: Request, reader: CurrentReader, circle_id: UUID, member_id: UUID | Literal["me"]
) -> None:
    """Leave with `me`. Only the person who started the circle can remove others. Their thoughts go
    with them."""
    await circles.remove_member(
        request.app.state.sessions,
        reader.id,
        circle_id,
        reader.id if member_id == "me" else member_id,
    )


@router.post("/{circle_id}/seen", status_code=status.HTTP_204_NO_CONTENT)
async def see_circle(request: Request, reader: CurrentReader, circle_id: UUID) -> None:
    """The reader has seen everything until now."""
    await circles.see(request.app.state.sessions, reader.id, circle_id)


@router.post("/{circle_id}/thoughts")
async def share_thoughts(
    request: Request, reader: CurrentReader, circle_id: UUID, new: NewThoughts
) -> CircleResponse:
    """Share takeaways or own words from the reader's journal, about the book of this circle.

    Without `hidden`, Blurt hides what looks like a spoiler. Tell the reader, and let them change
    it. Sending the same one again is safe.
    """
    state = request.app.state
    circle = await circles.share(
        state.sarvam,
        state.sessions,
        state.spoiler_checks,
        reader.id,
        circle_id,
        [(thought.entry_id, thought.text) for thought in new.thoughts],
        new.hidden,
    )
    return CircleResponse.model_validate(circle)


@router.patch("/{circle_id}/thoughts/{thought_id}")
async def hide_thought(
    request: Request,
    reader: CurrentReader,
    circle_id: UUID,
    thought_id: UUID,
    change: ThoughtChange,
) -> CircleResponse:
    """Cover one of the reader's own thoughts, or show it."""
    circle = await circles.hide(
        request.app.state.sessions, reader.id, circle_id, thought_id, change.hidden
    )
    return CircleResponse.model_validate(circle)


@router.delete("/{circle_id}/thoughts/{thought_id}", status_code=status.HTTP_204_NO_CONTENT)
async def take_back_thought(
    request: Request, reader: CurrentReader, circle_id: UUID, thought_id: UUID
) -> None:
    """Only the one who shared it can. The journal entry stays."""
    await circles.take_back(request.app.state.sessions, reader.id, circle_id, thought_id)
