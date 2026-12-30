"""Numbers for our private dashboard. If saving them fails, readers never notice."""

import asyncio
import logging
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.usage import Usage
from app.repositories import daily_use, feedback, usage
from app.repositories.database import Sessions
from app.repositories.tables import RequestRow, SarvamCallRow
from app.services import app_feedback
from app.services.limits import today

KEEP_FOR = timedelta(days=30)
ONE_DAY_SECONDS = 24 * 60 * 60

logger = logging.getLogger(__name__)


async def save(
    sessions: Sessions, used: Usage, *, endpoint: str, status: int, milliseconds: int
) -> None:
    async def add(reader_id: UUID | None) -> None:
        request = RequestRow(
            reader_id=reader_id,
            endpoint=endpoint,
            status=status,
            error_code=used.error_code,
            milliseconds=milliseconds,
        )
        calls = [SarvamCallRow(reader_id=reader_id, **asdict(call)) for call in used.calls]
        await usage.add(sessions, request, calls)

    try:
        try:
            await add(used.reader_id)
        except IntegrityError:
            # The reader was deleted meanwhile. We still paid for these calls, so count them
            await add(None)
    except SQLAlchemyError:
        logger.warning("Could not save what a request used", exc_info=True)


async def save_calls(sessions: Sessions, used: Usage) -> None:
    """For work that no request waits for, and for our own tests."""
    try:
        await usage.add_calls(
            sessions, [SarvamCallRow(reader_id=None, **asdict(call)) for call in used.calls]
        )
    except SQLAlchemyError:
        logger.warning("Could not save what the background or a test used", exc_info=True)


async def delete_old(sessions: Sessions) -> None:
    try:
        await usage.delete_before(sessions, datetime.now(UTC) - KEEP_FOR)
        await daily_use.delete_before(sessions, today())
        await feedback.delete_before(sessions, today() - app_feedback.KEEP_FOR)
    except SQLAlchemyError:
        logger.warning("Could not delete old rows", exc_info=True)


async def delete_old_every_day(sessions: Sessions) -> None:
    while True:
        await asyncio.sleep(ONE_DAY_SECONDS)
        await delete_old(sessions)
