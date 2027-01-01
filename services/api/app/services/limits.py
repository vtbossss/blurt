"""Daily limits, so a public link cannot use up our Sarvam credits, and one person cannot use up the
day for everyone."""

import hmac
import logging
import secrets
from collections import Counter
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone
from ipaddress import IPv6Address, ip_address, ip_network
from math import ceil
from time import monotonic
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.core import usage
from app.core.errors import ApiError, too_soon
from app.repositories import daily_use
from app.repositories.database import Sessions
from app.repositories.tables import PhotoUse, RecapUse, SpeechUse

# A new day starts at midnight in India
INDIA = timezone(timedelta(hours=5, minutes=30))
EVERYONE = "everyone"
# Homes and phones get a whole block of IPv6 addresses this size, so count the block as one
IPV6_BLOCK = 64
# Internet addresses are counted under a made-up name. Only this key, which is never saved, could
# lead back to one. Starting the backend again makes a new key, so their counts start again too
KEY = secrets.token_bytes(32)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SpeechLimits:
    """Seconds a day."""

    each_reader: int
    each_address: int
    everyone: int
    # A shorter recording counts as this much
    at_least: int = 0


@dataclass(frozen=True)
class RecapLimits:
    """New recaps a day. Playing a saved one is free, and never counts."""

    each_reader: int
    each_address: int
    everyone: int


@dataclass(frozen=True)
class PhotoLimits:
    """Photos of a page a day."""

    each_reader: int
    each_address: int
    everyone: int


@asynccontextmanager
async def count_speech(
    sessions: Sessions, limits: SpeechLimits, reader_id: UUID, address: str, seconds: float
) -> AsyncIterator[None]:
    """Count a recording before Sarvam gets it, or refuse it if it goes over a limit.

    Afterwards, give back the seconds that Sarvam cannot have charged for.
    """
    counted = max(seconds, limits.at_least)
    day = today()
    counts = _counts(limits, reader_id, address)
    full = await daily_use.add(sessions, SpeechUse, day, counted, counts)
    if full == EVERYONE:
        logger.warning("Everyone together reached today's speech limit")
        raise _over("Blurt has reached its limit for today. You can talk again tomorrow.")
    if full == str(reader_id):
        raise _over("That goes over your limit for today. You can talk again tomorrow.")
    if full:
        logger.warning("One internet address reached today's speech limit")
        raise _over("Your internet connection has reached its limit for today. Try again tomorrow.")
    try:
        yield
    finally:
        charged = usage.current().speech_seconds_charged()
        unused = counted - (max(charged, limits.at_least) if charged else 0)
        if unused > 0:
            try:
                await daily_use.take_off(sessions, SpeechUse, day, unused, counts)
            except SQLAlchemyError:
                # The reader still gets their answer. The count is only a little too high
                logger.warning("Could not give back unused speech", exc_info=True)


@asynccontextmanager
async def count_typing(
    sessions: Sessions, limits: SpeechLimits, reader_id: UUID, address: str
) -> AsyncIterator[None]:
    """Count a typed entry as a short recording, or refuse it if it goes over a limit.

    It costs far less than speech. But without a count, nobody could stop someone from sending
    thousands. Afterwards, give it back if Sarvam cannot have charged for anything.
    """
    day = today()
    counts = _counts(limits, reader_id, address)
    full = await daily_use.add(sessions, SpeechUse, day, limits.at_least, counts)
    if full == EVERYONE:
        logger.warning("Everyone together reached today's speech limit")
        raise _over("Blurt has reached its limit for today. You can add more tomorrow.")
    if full == str(reader_id):
        raise _over("That goes over your limit for today. You can add more tomorrow.")
    if full:
        logger.warning("One internet address reached today's speech limit")
        raise _over("Your internet connection has reached its limit for today. Try again tomorrow.")
    try:
        yield
    finally:
        if not usage.current().may_have_paid():
            try:
                await daily_use.take_off(sessions, SpeechUse, day, limits.at_least, counts)
            except SQLAlchemyError:
                logger.warning("Could not give back an unused typed entry", exc_info=True)


@asynccontextmanager
async def count_recap(
    sessions: Sessions, limits: RecapLimits, reader_id: UUID, address: str
) -> AsyncIterator[None]:
    """Count a new recap before we make it, or refuse it if it goes over a limit.

    Afterwards, give it back if Sarvam cannot have charged for speaking it.
    """
    day = today()
    counts = _counts(limits, reader_id, address)
    full = await daily_use.add(sessions, RecapUse, day, 1, counts)
    if full == EVERYONE:
        logger.warning("Everyone together reached today's recap limit")
        raise _over("Blurt has made all its recaps for today. Come back tomorrow for yours.")
    if full == str(reader_id):
        raise _over("You've had all your new recaps for today. Come back tomorrow for the next.")
    if full:
        logger.warning("One internet address reached today's recap limit")
        raise _over("Your internet connection has had all its new recaps for today. Try tomorrow.")
    try:
        yield
    finally:
        if not usage.current().may_have_paid_for("voice"):
            try:
                await daily_use.take_off(sessions, RecapUse, day, 1, counts)
            except SQLAlchemyError:
                logger.warning("Could not give back an unused recap", exc_info=True)


@asynccontextmanager
async def count_photo(
    sessions: Sessions, limits: PhotoLimits, reader_id: UUID, address: str
) -> AsyncIterator[None]:
    """Count a photo before Sarvam reads it, or refuse it if it goes over a limit.

    Afterwards, give it back if Sarvam cannot have charged for reading it.
    """
    day = today()
    counts = _counts(limits, reader_id, address)
    full = await daily_use.add(sessions, PhotoUse, day, 1, counts)
    if full:
        if full == EVERYONE:
            logger.warning("Everyone together reached today's photo limit")
        raise _over("Those were all the photos for today. You can add more tomorrow.")
    try:
        yield
    finally:
        if not usage.current().may_have_paid_for("photo"):
            try:
                await daily_use.take_off(sessions, PhotoUse, day, 1, counts)
            except SQLAlchemyError:
                logger.warning("Could not give back an unused photo", exc_info=True)


async def photos_left(
    sessions: Sessions, limits: PhotoLimits, reader_id: UUID, address: str
) -> int:
    counts = _counts(limits, reader_id, address)
    left = [
        limit - await daily_use.find(sessions, PhotoUse, today(), who)
        for who, limit in counts.items()
    ]
    return max(0, int(min(left)))


class NewGuests:
    """Counts new guests from each internet address.

    Only in memory, so addresses are never saved. Starting the backend again clears it, and it
    works because we run one backend process.
    """

    def __init__(self, each_address: int) -> None:
        self._each_address = each_address
        self._day = today()
        self._counts: Counter[str] = Counter()

    def add(self, address: str) -> None:
        if self._day != today():
            self._day = today()
            self._counts.clear()
        who = place(address)
        if self._counts[who] >= self._each_address:
            raise _over("Too many new readers started from here today. Try again tomorrow.")
        self._counts[who] += 1


class SpoilerChecks:
    """Counts how often we looked for spoilers today. Over the limit, thoughts are hidden without
    looking, so nobody can use up our credits with it. Only in memory, like the guests."""

    def __init__(self, each_reader: int = 200, everyone: int = 5000) -> None:
        self._each_reader = each_reader
        self._everyone = everyone
        self._day = today()
        self._counts: Counter[UUID] = Counter()

    def take(self, reader_id: UUID, thoughts: int) -> bool:
        if self._day != today():
            self._day = today()
            self._counts.clear()
        if (
            self._counts[reader_id] + thoughts > self._each_reader
            or self._counts.total() + thoughts > self._everyone
        ):
            return False
        self._counts[reader_id] += thoughts
        return True


class BlurtLimits:
    """Counts what people post in public today. Only in memory, like the guests.

    A refused blurt gives back its place, so people can say it in another way. But each try is a
    check that we pay for, so those have limits too.
    """

    def __init__(
        self,
        each_reader: int = 5,
        checks_each_reader: int = 20,
        # Many phones on mobile data can share one address
        checks_each_address: int = 100,
        checks_everyone: int = 2000,
        # Three hide a blurt, so one person with many guests cannot empty the window
        reports_each_address: int = 10,
    ) -> None:
        self._each_reader = each_reader
        self._checks_each_reader = checks_each_reader
        self._checks_each_address = checks_each_address
        self._checks_everyone = checks_everyone
        self._reports_each_address = reports_each_address
        self._day = today()
        self._posts: Counter[UUID] = Counter()
        self._checks: Counter[UUID | str] = Counter()
        self._reports: Counter[str] = Counter()

    def take_post(self, reader_id: UUID, address: str) -> None:
        """Before the check, so that many at the same moment count too."""
        self._start_day()
        who = place(address)
        if self._posts[reader_id] >= self._each_reader:
            raise _over("Those were all your blurts for today. Come back tomorrow for more.")
        if self._checks[reader_id] >= self._checks_each_reader:
            raise _over("That was a lot for one day. You can post again tomorrow.")
        if self._checks[who] >= self._checks_each_address:
            logger.warning("One internet address reached today's limit for blurts")
            raise _over("Your internet connection has reached its limit for today. Try tomorrow.")
        if self._checks[EVERYONE] >= self._checks_everyone:
            logger.warning("Everyone together reached today's limit for blurts")
            raise _over("That's all the blurts for today. Come back tomorrow.")
        self._posts[reader_id] += 1
        self._checks.update((reader_id, who, EVERYONE))

    def give_back(self, reader_id: UUID, address: str, *, check: bool) -> None:
        """It was not posted. `check` if Sarvam cannot have charged for it either."""
        self._posts[reader_id] -= 1
        if check:
            self._checks.subtract((reader_id, place(address), EVERYONE))

    def take_report(self, address: str) -> None:
        self._start_day()
        who = place(address)
        if self._reports[who] >= self._reports_each_address:
            logger.warning("One internet address reached today's limit for reports")
            raise _over("Thank you. You have reported a lot today, and can go on tomorrow.")
        self._reports[who] += 1

    def _start_day(self) -> None:
        if self._day != today():
            self._day = today()
            for counts in (self._posts, self._checks, self._reports):
                counts.clear()


class CodeLimits:
    """Counts the login codes that we email today. Only in memory, like the guests. If that starts
    again during a day, Resend still stops us, and never charges."""

    def __init__(
        self,
        *,
        each_email: int,
        each_device: int,
        each_address: int,
        everyone: int,
        seconds_between: int,
    ) -> None:
        self._limits = each_device, each_email, each_address, everyone
        self._seconds_between = seconds_between
        self._day = today()
        self._counts: Counter[str] = Counter()
        # When each device may ask again
        self._next: dict[str, float] = {}

    def take(self, device: str, inbox: str, address: str) -> None:
        now = monotonic()
        self._next = {who: at for who, at in self._next.items() if at > now}
        if device in self._next:
            raise too_soon(ceil(self._next[device] - now))
        if self._day != today():
            self._day = today()
            self._counts.clear()
        names = self._names(device, inbox, address)
        if any(self._counts[who] >= limit for who, limit in zip(names, self._limits, strict=True)):
            if self._counts[EVERYONE] >= self._limits[-1]:
                logger.warning("Everyone together reached today's limit for login codes")
            raise _over("That was too many tries. Your journal is safe here. Try again tomorrow.")
        self._counts.update(names)
        self._next[device] = now + self._seconds_between

    def give_back(self, device: str, inbox: str, address: str) -> None:
        """The email was not sent."""
        self._counts.subtract(self._names(device, inbox, address))
        self._next.pop(device, None)

    def _names(self, device: str, inbox: str, address: str) -> tuple[str, ...]:
        return f"device {device}", f"email {inbox}", f"address {place(address)}", EVERYONE


class CheckLimits:
    """Counts how often people ask what a book says about their thoughts. It costs a few paise, so
    it is only in memory, like the guests. Photos cost more, and have limits of their own."""

    def __init__(
        self, *, each_reader: int = 20, each_address: int = 100, everyone: int = 1000
    ) -> None:
        self._limits = each_reader, each_address, everyone
        self._day = today()
        self._counts: Counter[UUID | str] = Counter()

    def take(self, reader_id: UUID, address: str) -> None:
        if self._day != today():
            self._day = today()
            self._counts.clear()
        names: tuple[UUID | str, ...] = (reader_id, place(address), EVERYONE)
        if any(self._counts[who] >= limit for who, limit in zip(names, self._limits, strict=True)):
            raise _over("Those were all the checks for today. You can go on tomorrow.")
        self._counts.update(names)


def day_began() -> datetime:
    return datetime.combine(today(), time(), INDIA)


def today() -> date:
    return datetime.now(UTC).astimezone(INDIA).date()


def _counts(
    limits: SpeechLimits | RecapLimits | PhotoLimits, reader_id: UUID, address: str
) -> dict[str, float]:
    """What to count, with the limit of each. Always in this order, so two requests at the same
    moment never block each other."""
    hidden = hmac.new(KEY, place(address).encode(), "sha256").hexdigest()
    return {
        str(reader_id): limits.each_reader,
        f"address {hidden}": limits.each_address,
        EVERYONE: limits.everyone,
    }


def place(address: str) -> str:
    """Who to count for this internet address."""
    try:
        parsed = ip_address(address)
    except ValueError:
        return address
    if isinstance(parsed, IPv6Address):
        return str(ip_network((parsed, IPV6_BLOCK), strict=False))
    return address


def _over(message: str) -> ApiError:
    return ApiError(429, "daily_limit", message)
