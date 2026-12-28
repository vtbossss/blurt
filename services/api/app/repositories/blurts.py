"""Save and find blurts, and the made-up names of who wrote them."""

import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from uuid import UUID

from sqlalchemy import Row, Select, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.books import SharedBook
from app.repositories.database import Sessions
from app.repositories.tables import Blurt, BlurtName


@dataclass(frozen=True)
class SavedBlurt:
    id: UUID
    # A newer one has a higher number
    number: int
    author_id: UUID
    author_name: int
    client_id: str
    book: SharedBook
    text: str
    language: str | None
    spoiler: bool
    created_at: datetime


async def find_newest(sessions: Sessions, *, at_most: int) -> Sequence[SavedBlurt]:
    """Oldest first."""
    async with sessions() as session:
        rows = await session.execute(_all().order_by(Blurt.number.desc()).limit(at_most))
        return [_saved(row) for row in rows][::-1]


async def add(
    sessions: Sessions,
    author_id: UUID,
    client_id: str,
    *,
    book: SharedBook,
    text: str,
    language: str | None,
    spoiler: bool,
    names: int,
    keep: int,
) -> SavedBlurt:
    """Save a blurt, and delete the ones that are no longer among the newest. The first one also
    gives its author a name."""
    async with sessions.begin() as session:
        if await session.get(BlurtName, author_id) is None:
            session.add(BlurtName(reader_id=author_id, number=await _free_name(session, names)))
            await session.flush()
        blurt = Blurt(
            author_id=author_id,
            client_id=client_id,
            **vars(book),
            text=text,
            language=language,
            spoiler=spoiler,
        )
        session.add(blurt)
        await session.flush()
        saved = _saved((await session.execute(_all().where(Blurt.id == blurt.id))).one())
        too_old = select(Blurt.id).order_by(Blurt.number.desc()).offset(keep)
        await session.execute(delete(Blurt).where(Blurt.id.in_(too_old)))
        return saved


async def remove(sessions: Sessions, author_id: UUID, blurt_id: UUID) -> bool:
    """Says whether there was one. False if it belongs to someone else."""
    query = delete(Blurt).where(Blurt.id == blurt_id, Blurt.author_id == author_id)
    async with sessions.begin() as session:
        return await session.scalar(query.returning(Blurt.id)) is not None


async def _free_name(session: AsyncSession, names: int) -> int:
    """Any name that nobody has. Only when all are taken, people start to share them."""
    taken = set(await session.scalars(select(BlurtName.number)))
    for first in count(0, names):
        free = [number for number in range(first, first + names) if number not in taken]
        if free:
            return secrets.choice(free)
    raise AssertionError("Numbers never end")


def _all() -> Select[Blurt, int]:
    return select(Blurt, BlurtName.number).join(BlurtName, BlurtName.reader_id == Blurt.author_id)


def _saved(row: Row[Blurt, int]) -> SavedBlurt:
    blurt, author_name = row
    return SavedBlurt(
        id=blurt.id,
        number=blurt.number,
        author_id=blurt.author_id,
        author_name=author_name,
        client_id=blurt.client_id,
        book=SharedBook(blurt.title, blurt.author, blurt.cover_url, blurt.catalogue_id),
        text=blurt.text,
        language=blurt.language,
        spoiler=blurt.spoiler,
        created_at=blurt.created_at,
    )
