from fastapi import APIRouter, Depends, Request, status

from app.api.address import Address
from app.api.reader import CurrentReader, Device
from app.core.errors import not_found
from app.schemas.login import (
    CodeRequest,
    LoggedInResponse,
    LoginRequest,
    LoginResponse,
    NeedsYes,
)
from app.services import logins


async def _only_if_open(request: Request) -> None:
    """While it is closed, the app shows no login anywhere."""
    if not request.app.state.login_open:
        raise not_found()


router = APIRouter(prefix="/v1/me/login", dependencies=[Depends(_only_if_open)])


@router.get("")
async def get_login(request: Request, reader: CurrentReader) -> LoginResponse:
    """Which email this journal has. `null` for a guest."""
    return LoginResponse(email=await logins.find_email(request.app.state.sessions, reader))


@router.post("/code", status_code=status.HTTP_204_NO_CONTENT)
async def send_code(
    request: Request, reader: CurrentReader, device: Device, address: Address, asked: CodeRequest
) -> None:
    """Email a code that works for 10 minutes, once, and only on this device.

    The answer is the same for every email, whether it has a journal or not.
    """
    state = request.app.state
    await logins.send_code(
        state.sessions,
        state.mail,
        state.login_codes,
        state.code_limits,
        reader,
        device,
        email=asked.email,
        language=asked.language,
        address=address,
    )


@router.post("")
async def log_in(
    request: Request, reader: CurrentReader, device: Device, login: LoginRequest
) -> LoggedInResponse:
    """Check the code. A new email is added to this journal. If the email has a journal already,
    this device opens that one from now on, with the same token.

    The same call again gives the same answer, for as long as the code works.
    """
    state = request.app.state
    done = await logins.log_in(
        state.sessions,
        state.login_codes,
        state.known_readers,
        state.recordings,
        reader,
        device,
        email=login.email,
        digits=login.code,
    )
    waits = done.books_to_join
    return LoggedInResponse(
        email=done.email,
        joined=done.joined,
        moved_books=[],
        needs_yes=None if waits is None else NeedsYes(books=waits),
    )
