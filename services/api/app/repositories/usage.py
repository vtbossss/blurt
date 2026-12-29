"""Save what each request used, and delete it when it is old."""

from datetime import datetime

from sqlalchemy import delete

from app.repositories.database import Sessions
from app.repositories.tables import RequestRow, SarvamCallRow, ServerCheck


async def add(sessions: Sessions, request: RequestRow, calls: list[SarvamCallRow]) -> None:
    async with sessions.begin() as session:
        session.add_all([request, *calls])


async def add_calls(sessions: Sessions, calls: list[SarvamCallRow]) -> None:
    async with sessions.begin() as session:
        session.add_all(calls)


async def delete_before(sessions: Sessions, moment: datetime) -> None:
    async with sessions.begin() as session:
        for table in (RequestRow, SarvamCallRow, ServerCheck):
            await session.execute(delete(table).where(table.created_at < moment))
