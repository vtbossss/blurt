from fastapi import APIRouter, Depends, Request, status

from app.api.address import Address
from app.api.reader import CurrentReader, Device
from app.core.errors import not_found
from app.schemas.login import (
    CodeRequest,
    LoggedInResponse,
    LoginRequest,
    LoginResponse,
    MovedBook,
    NeedsYes,
)
from app.services import logins
from app.services.logins import Memory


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

    If both have something, the answer is `needs_yes`, and nothing changes. After the reader's yes,
    send the same again with `join`. Everything here then moves to the journal of the email, for
    good.

    The same call again gives the same answer, for as long as the code works.
    """
    state = request.app.state
    done = await logins.log_in(
        state.sessions,
        state.login_codes,
        Memory(state.known_readers, state.recordings, state.window, state.recap_maker),
        reader,
        device,
        email=login.email,
        digits=login.code,
        join=login.join,
    )
    waits = done.books_to_join
    return LoggedInResponse(
        email=done.email,
        joined=done.joined,
        moved_books=[MovedBook(from_=book.old, to=book.new) for book in done.moved_books],
        needs_yes=None if waits is None else NeedsYes(books=waits),
    )


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def log_out(request: Request, reader: CurrentReader, device: Device) -> None:
    """Log out on this device. Its token stops working at once, and the app starts as a new guest.

    The journal stays, and opens again with the same email. If the first answer gets lost, the
    second gives `unauthorized`, which means that it is done.
    """
    state = request.app.state
    await logins.log_out(state.sessions, state.known_readers, state.login_codes, reader, device)


@router.delete("/others", status_code=status.HTTP_204_NO_CONTENT)
async def log_out_others(request: Request, reader: CurrentReader, device: Device) -> None:
    """Log out everywhere else, such as on a lost phone. This device stays logged in."""
    state = request.app.state
    await logins.log_out_others(state.sessions, state.known_readers, reader, device)
