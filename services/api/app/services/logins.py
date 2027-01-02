"""Login with an email and a code, so that one journal opens on several devices.

Everyone starts as a guest, and the token of a device never changes. Only which journal it opens.
"""

import asyncio
import hmac
import logging
from dataclasses import dataclass, field
from time import monotonic
from uuid import UUID

from app.clients.mail import Mail, MailFailed
from app.core import usage
from app.core.errors import ApiError, not_found
from app.repositories import logins
from app.repositories.database import Sessions
from app.repositories.joining import MovedBook
from app.repositories.logins import TwoJournals
from app.repositories.tables import Reader
from app.services import inbox
from app.services.blurts import Window
from app.services.limits import CodeLimits
from app.services.login_email import AppLanguage, write
from app.services.readers import KnownReaders
from app.services.recordings import Recordings
from app.services.saved_recaps import RecapMaker

CODE_MINUTES = 10
TRIES = 5

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LoggedIn:
    # Shortened. Empty while the journals wait for a yes
    email: str | None
    # If this device opens another journal than before
    joined: bool = False
    # How many books the guest has, if both journals have something
    books_to_join: int | None = None
    # Books that were in both, after the journals joined
    moved_books: list[MovedBook] = field(default_factory=list)


@dataclass
class _Code:
    inbox: str
    digits: str = field(repr=False)
    until: float
    tries: int = TRIES
    # So that the same call again gives the same answer, because the first one can get lost
    answer: LoggedIn | None = None
    turn: asyncio.Lock = field(default_factory=asyncio.Lock)


@dataclass(frozen=True)
class Memory:
    """What we remember about readers outside Postgres. It must say the same after a guest joined
    another journal."""

    known: KnownReaders
    recordings: Recordings
    window: Window
    recap_maker: RecapMaker

    async def join(self, guest_id: UUID, owner_id: UUID, blurt_name: int | None) -> None:
        self.known.forget(guest_id)
        self.recordings.forget_reader(guest_id)
        self.recap_maker.look_again()
        await self.window.join_reader(guest_id, owner_id, blurt_name)


class Codes:
    """The newest code of each device. Only in memory, so we never save the email of someone who
    does not log in. Starting the backend again forgets them, and then people ask for a new one."""

    def __init__(self) -> None:
        self._codes: dict[str, _Code] = {}

    def add(self, device: str, inbox_name: str, digits: str) -> None:
        now = monotonic()
        self._codes = {who: code for who, code in self._codes.items() if code.until > now}
        self._codes[device] = _Code(inbox_name, digits, now + CODE_MINUTES * 60)

    def find(self, device: str) -> _Code | None:
        code = self._codes.get(device)
        return code if code and code.until > monotonic() else None

    def forget(self, device: str) -> None:
        self._codes.pop(device, None)


async def find_email(sessions: Sessions, reader: Reader) -> str | None:
    address = await logins.find_address(sessions, reader.id)
    return inbox.shorten(address) if address else None


async def send_code(
    sessions: Sessions,
    mail: Mail,
    codes: Codes,
    limits: CodeLimits,
    reader: Reader,
    device: str,
    *,
    email: str,
    language: AppLanguage,
    address: str,
) -> None:
    """Never says whether we know this email, or anybody could find out who uses Blurt."""
    to = inbox.read(email)
    if await logins.find_address(sessions, reader.id):
        raise _log_out_first()
    limits.take(device, to.name, address)
    if not await mail.can_receive(to.address):
        limits.give_back(device, to.name, address)
        raise inbox.does_not_work()
    digits = mail.new_code()
    # Before we send it, because it can arrive even if we get no answer
    codes.add(device, to.name, digits)
    try:
        await mail.send(to.address, *write(language, digits, CODE_MINUTES))
    except MailFailed as problem:
        logger.warning("A login code was not sent: %s", problem)
        if not problem.maybe_sent:
            codes.forget(device)
            limits.give_back(device, to.name, address)
        raise ApiError(
            503,
            "email_unavailable",
            "We can't send emails just now. Your journal is safe here. Try again later.",
            retry=True,
        ) from None


async def log_in(
    sessions: Sessions,
    codes: Codes,
    memory: Memory,
    reader: Reader,
    device: str,
    *,
    email: str,
    digits: str,
    join: bool,
) -> LoggedIn:
    to = inbox.read(email)
    code = codes.find(device)
    if code is None:
        raise _wrong()
    async with code.turn:
        right = code.inbox == to.name and hmac.compare_digest(code.digits, digits)
        if code.tries <= 0 or not right:
            code.tries -= 1
            raise _wrong()
        if code.answer is None:
            answer = await _open(sessions, memory, reader, device, to, join=join)
            if answer.books_to_join is not None:
                # The same code works again, with their yes
                return answer
            code.answer = answer
        return code.answer


async def log_out(
    sessions: Sessions, known: KnownReaders, codes: Codes, reader: Reader, device: str
) -> None:
    """Only this device. The journal opens again with the same email."""
    await _only_with_an_email(sessions, reader)
    await logins.log_out(sessions, device)
    known.forget_token(device)
    codes.forget(device)


async def log_out_others(
    sessions: Sessions, known: KnownReaders, reader: Reader, device: str
) -> None:
    """For a lost phone. Every other token of this journal stops at once."""
    await _only_with_an_email(sessions, reader)
    await logins.log_out_others(sessions, reader.id, device)
    # This one too, but it is found again the next time
    known.forget(reader.id)


async def _only_with_an_email(sessions: Sessions, reader: Reader) -> None:
    """A guest who logs out could never open their journal again."""
    if await logins.find_address(sessions, reader.id) is None:
        raise ApiError(422, "invalid_input", "Add an email first, or your journal would be lost.")


async def _open(
    sessions: Sessions, memory: Memory, reader: Reader, device: str, to: inbox.Inbox, *, join: bool
) -> LoggedIn:
    opened = await logins.open_journal(
        sessions, reader.id, device, address=to.address, inbox=to.name, join=join
    )
    if opened == "gone":
        raise not_found()
    if opened == "other_email":
        raise _log_out_first()
    if isinstance(opened, TwoJournals):
        return LoggedIn(email=None, books_to_join=opened.books)
    joined = opened.reader_id != reader.id
    if joined:
        await memory.join(reader.id, opened.reader_id, opened.blurt_name)
        usage.current().reader_id = opened.reader_id
    return LoggedIn(
        email=inbox.shorten(opened.address), joined=joined, moved_books=opened.moved_books
    )


def _wrong() -> ApiError:
    return ApiError(422, "code_wrong", "This code is wrong or too old. Ask for a new one.")


def _log_out_first() -> ApiError:
    return ApiError(422, "invalid_input", "Log out first, to use another email.")
