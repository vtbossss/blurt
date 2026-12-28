"""What people think of Blurt."""

from datetime import date

from sqlalchemy import delete

from app.repositories.database import Sessions
from app.repositories.tables import Feedback


async def add(sessions: Sessions, feedback: Feedback) -> None:
    async with sessions.begin() as session:
        session.add(feedback)


async def delete_before(sessions: Sessions, day: date) -> None:
    async with sessions.begin() as session:
        await session.execute(delete(Feedback).where(Feedback.day < day))
