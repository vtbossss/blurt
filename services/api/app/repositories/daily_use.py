"""Count what is used each day: seconds of speech, new recaps, or photos of a page.

Each count has a name: a reader's ID, or everyone.
"""

from collections.abc import Collection, Mapping, Sequence
from datetime import date

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import PhotoUse, RecapUse, SpeechUse

type Table = type[SpeechUse] | type[RecapUse] | type[PhotoUse]


async def add(
    sessions: Sessions, table: Table, day: date, amount: float, limits: Mapping[str, float]
) -> str | None:
    """Add to every count, or to none if one would pass its limit. Returns that one's name.

    Postgres checks and adds in one step, so two requests at the same moment cannot both take
    what is left.
    """
    async with sessions() as session:
        for who, limit in limits.items():
            query = (
                insert(table)
                .values(day=day, who=who, amount=amount)
                .on_conflict_do_update(
                    index_elements=[table.day, table.who],
                    set_={table.amount: table.amount + amount},
                    where=table.amount + amount <= limit,
                )
                .returning(table.who)
            )
            if amount > limit or await session.scalar(query) is None:
                # Leaving without a commit undoes the counts before this one
                return who
        await session.commit()
    return None


async def take_off(
    sessions: Sessions, table: Table, day: date, amount: float, names: Collection[str]
) -> None:
    async with sessions.begin() as session:
        # One at a time and in the same order as above, so two requests never block each other
        for who in names:
            await session.execute(
                update(table)
                .where(table.day == day, table.who == who)
                .values(amount=table.amount - amount)
            )


async def find(sessions: Sessions, table: Table, day: date, who: str) -> float:
    async with sessions() as session:
        query = select(table.amount).where(table.day == day, table.who == who)
        return await session.scalar(query) or 0


async def reset(sessions: Sessions, day: date, names: Sequence[str] | None = None) -> None:
    """Start these counts again, or every count."""
    async with sessions.begin() as session:
        for table in (SpeechUse, RecapUse, PhotoUse):
            query = delete(table).where(table.day == day)
            await session.execute(query if names is None else query.where(table.who.in_(names)))


async def delete_before(sessions: Sessions, day: date) -> None:
    async with sessions.begin() as session:
        for table in (SpeechUse, RecapUse, PhotoUse):
            await session.execute(delete(table).where(table.day < day))
