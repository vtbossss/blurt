"""Save and find blurts, and the made-up names of who wrote them."""

import secrets
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from typing import Literal
from uuid import UUID

from sqlalchemy import Row, Select, delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.books import SharedBook
from app.repositories.database import Sessions
from app.repositories.tables import Blurt, BlurtFelt, BlurtName, BlurtReport, HiddenPerson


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


@dataclass(frozen=True)
class ReportedBlurt:
    id: UUID
    title: str
    author: str
    text: str
    hidden: bool
    reasons: list[str]


async def find_newest(sessions: Sessions, *, at_most: int) -> Sequence[SavedBlurt]:
    """Those that are not hidden, oldest first."""
    query = _all().where(Blurt.status != "hidden").order_by(Blurt.number.desc()).limit(at_most)
    async with sessions() as session:
        rows = await session.execute(query)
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


async def find_felt(sessions: Sessions, ids: Collection[UUID]) -> Sequence[tuple[UUID, UUID]]:
    """Which of these blurts were felt too, and by whom."""
    query = select(BlurtFelt.blurt_id, BlurtFelt.reader_id).where(BlurtFelt.blurt_id.in_(ids))
    async with sessions() as session:
        return [(blurt_id, reader_id) for blurt_id, reader_id in await session.execute(query)]


async def feel(sessions: Sessions, reader_id: UUID, blurt_id: UUID, *, too: bool) -> None:
    """Say that they felt it too, or take that back."""
    row = {"blurt_id": blurt_id, "reader_id": reader_id}
    async with sessions.begin() as session:
        if too:
            await session.execute(insert(BlurtFelt).values(row).on_conflict_do_nothing())
        else:
            await session.execute(delete(BlurtFelt).filter_by(**row))


async def report(
    sessions: Sessions, reader_id: UUID, blurt_id: UUID, reason: str, *, enough: int
) -> Literal["not_found", "own", "saved", "hidden"]:
    """Save a report, once for each reader. With `enough` of them, the blurt is hidden."""
    async with sessions.begin() as session:
        # Held, so that two reports at the same moment are both counted
        blurt = await session.get(Blurt, blurt_id, with_for_update=True)
        if blurt is None or blurt.status == "hidden":
            return "not_found"
        if blurt.author_id == reader_id:
            return "own"
        new = insert(BlurtReport).values(blurt_id=blurt_id, reader_id=reader_id, reason=reason)
        await session.execute(new.on_conflict_do_nothing())
        reports = select(func.count()).where(BlurtReport.blurt_id == blurt_id)
        if blurt.status == "shown" and (await session.scalar(reports) or 0) >= enough:
            blurt.status = "hidden"
            return "hidden"
        return "saved"


async def hide_person(sessions: Sessions, reader_id: UUID, person_id: UUID) -> None:
    new = insert(HiddenPerson).values(reader_id=reader_id, person_id=person_id)
    async with sessions.begin() as session:
        await session.execute(new.on_conflict_do_nothing())


async def find_reports(sessions: Sessions) -> Sequence[tuple[UUID, UUID]]:
    """Who reported which blurt."""
    async with sessions() as session:
        rows = await session.execute(select(BlurtReport.reader_id, BlurtReport.blurt_id))
        return [(reader_id, blurt_id) for reader_id, blurt_id in rows]


async def find_hidden_people(sessions: Sessions) -> Sequence[tuple[UUID, UUID]]:
    """Who does not want to see whom."""
    async with sessions() as session:
        rows = await session.execute(select(HiddenPerson.reader_id, HiddenPerson.person_id))
        return [(reader_id, person_id) for reader_id, person_id in rows]


async def find_reported(sessions: Sessions) -> Sequence[ReportedBlurt]:
    """What one of us still has to look at. The hidden ones first, and then the oldest."""
    query = (
        select(Blurt, func.array_agg(BlurtReport.reason))
        .join(BlurtReport, BlurtReport.blurt_id == Blurt.id)
        .where(Blurt.status != "kept")
        .group_by(Blurt.id)
        .order_by((Blurt.status == "hidden").desc(), Blurt.number)
    )
    async with sessions() as session:
        return [
            ReportedBlurt(
                blurt.id,
                blurt.title,
                blurt.author,
                blurt.text,
                blurt.status == "hidden",
                list(reasons),
            )
            for blurt, reasons in await session.execute(query)
        ]


async def take_down(sessions: Sessions, blurt_id: UUID) -> None:
    """Delete one for everyone, whoever wrote it."""
    async with sessions.begin() as session:
        await session.execute(delete(Blurt).where(Blurt.id == blurt_id))


async def keep(sessions: Sessions, blurt_id: UUID) -> None:
    async with sessions.begin() as session:
        await session.execute(update(Blurt).where(Blurt.id == blurt_id).values(status="kept"))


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
