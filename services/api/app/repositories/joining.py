"""Move everything of a guest into the journal of their email. Nobody can undo it.

It runs inside one transaction that holds both people, so all of it happens, or nothing. What the
journal of the email says wins, and IDs stay the same. Only a book that is in both keeps one ID.
"""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Select,
    String,
    cast,
    delete,
    func,
    literal,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import InstrumentedAttribute, aliased

from app.repositories import circles
from app.repositories.tables import (
    Blurt,
    BlurtFelt,
    BlurtName,
    BlurtReport,
    Book,
    CircleMember,
    Entry,
    Friendship,
    HiddenPerson,
    Invite,
    InviteUse,
    Pin,
    Profile,
    Reader,
    Recap,
    Thought,
)


@dataclass(frozen=True)
class MovedBook:
    """It was in both. Its entries are now in the other one."""

    old: UUID
    new: UUID


async def join(session: AsyncSession, guest_id: UUID, owner_id: UUID) -> list[MovedBook]:
    """The caller holds both with `FOR UPDATE`, and deletes the guest afterwards, with whatever this
    leaves behind."""
    ids = {*await circles.find_ids(session, guest_id), *await circles.find_ids(session, owner_id)}
    await circles.lock(session, ids)
    moved = await _join_books(session, guest_id, owner_id)
    await _free_client_ids(session, Pin.reader_id, Pin.client_id, Pin.id, guest_id, owner_id)
    await session.execute(update(Pin).where(Pin.reader_id == guest_id).values(reader_id=owner_id))
    await _join_circles(session, guest_id, owner_id)
    await _join_friends(session, guest_id, owner_id)
    await _join_blurts(session, guest_id, owner_id)
    await _fill_settings(session, guest_id, owner_id)
    return moved


async def _join_books(session: AsyncSession, guest_id: UUID, owner_id: UUID) -> list[MovedBook]:
    # An entry that is being saved holds its book. So this waits for it, and then it moves too. One
    # that comes later finds no book, and the app sends it again with the new ID
    both = select(Book.id).where(Book.reader_id.in_((guest_id, owner_id)))
    await session.execute(both.order_by(Book.id).with_for_update())
    old, new = aliased(Book), aliased(Book)
    pairs = (
        select(old, new)
        .join(new, new.same_book == old.same_book)
        .where(old.reader_id == guest_id, new.reader_id == owner_id)
        .order_by(old.created_at, old.id)
    )
    moved = []
    for one, other in (await session.execute(pairs)).all():
        await _free_client_ids(session, Entry.book_id, Entry.client_id, Entry.id, one.id, other.id)
        entries = update(Entry).where(Entry.book_id == one.id).values(book_id=other.id)
        if (await session.scalars(entries.returning(Entry.id))).all():
            # It does not tell what came in now
            await session.execute(delete(Recap).where(Recap.book_id == other.id))
        await session.execute(update(Pin).where(Pin.book_id == one.id).values(book_id=other.id))
        await session.execute(
            update(Book)
            .where(Book.id == other.id)
            .values(
                # Hidden in one of them means that they do not want friends to see it
                hidden_from_friends=or_(Book.hidden_from_friends, literal(one.hidden_from_friends)),
                pages=func.coalesce(Book.pages, one.pages),
                cover_url=func.coalesce(Book.cover_url, one.cover_url),
                # Postgres leaves out an empty one
                last_read_at=func.greatest(Book.last_read_at, one.last_read_at),
                created_at=func.least(Book.created_at, one.created_at),
            )
        )
        moved.append(MovedBook(old=one.id, new=other.id))
    rest = update(Book).where(
        Book.reader_id == guest_id, Book.id.not_in([book.old for book in moved])
    )
    await session.execute(rest.values(reader_id=owner_id))
    return moved


async def _join_circles(session: AsyncSession, guest_id: UUID, owner_id: UUID) -> None:
    """In a circle with both, they become one member, who has been there since the first of them."""
    new = insert(CircleMember).from_select(
        ["circle_id", "reader_id", "place", "joined_at", "seen_at"],
        select(
            CircleMember.circle_id,
            _id(owner_id),
            CircleMember.place,
            CircleMember.joined_at,
            CircleMember.seen_at,
        ).where(CircleMember.reader_id == guest_id),
    )
    await session.execute(
        new.on_conflict_do_update(
            index_elements=[CircleMember.circle_id, CircleMember.reader_id],
            set_={
                CircleMember.place: func.least(CircleMember.place, new.excluded.place),
                CircleMember.joined_at: func.least(CircleMember.joined_at, new.excluded.joined_at),
                CircleMember.seen_at: func.greatest(CircleMember.seen_at, new.excluded.seen_at),
            },
        )
    )
    await session.execute(
        update(Thought).where(Thought.author_id == guest_id).values(author_id=owner_id)
    )


async def _join_friends(session: AsyncSession, guest_id: UUID, owner_id: UUID) -> None:
    """The two can be friends of each other. Nobody is their own friend, so that one goes."""
    await _copy(
        session,
        Friendship,
        select(_id(owner_id), Friendship.friend_id, Friendship.created_at).where(
            Friendship.reader_id == guest_id, Friendship.friend_id != owner_id
        ),
    )
    await _copy(
        session,
        Friendship,
        select(Friendship.reader_id, _id(owner_id), Friendship.created_at).where(
            Friendship.friend_id == guest_id, Friendship.reader_id != owner_id
        ),
    )
    await session.execute(
        update(Invite).where(Invite.reader_id == guest_id).values(reader_id=owner_id)
    )
    await _copy(
        session,
        InviteUse,
        select(InviteUse.invite_id, _id(owner_id)).where(InviteUse.reader_id == guest_id),
    )
    own = select(Invite.id).where(Invite.reader_id == owner_id)
    await session.execute(
        delete(InviteUse).where(InviteUse.reader_id == owner_id, InviteUse.invite_id.in_(own))
    )


async def _join_blurts(session: AsyncSession, guest_id: UUID, owner_id: UUID) -> None:
    """One person has one made-up name. Without one yet, they keep the guest's."""
    name = await session.scalar(select(BlurtName.number).where(BlurtName.reader_id == guest_id))
    if name is not None:
        if await session.get(BlurtName, owner_id) is None:
            # Nobody can have the same number, so the guest first gets one that is never used
            await session.execute(
                update(BlurtName).where(BlurtName.reader_id == guest_id).values(number=-1 - name)
            )
            await session.execute(insert(BlurtName).values(reader_id=owner_id, number=name))
        await _free_client_ids(
            session, Blurt.author_id, Blurt.client_id, Blurt.id, guest_id, owner_id
        )
        await session.execute(
            update(Blurt).where(Blurt.author_id == guest_id).values(author_id=owner_id)
        )
    await _copy(
        session,
        BlurtFelt,
        select(BlurtFelt.blurt_id, _id(owner_id)).where(BlurtFelt.reader_id == guest_id),
    )
    await _copy(
        session,
        BlurtReport,
        select(BlurtReport.blurt_id, _id(owner_id), BlurtReport.reason).where(
            BlurtReport.reader_id == guest_id
        ),
    )
    # Nobody feels or reports their own
    own = select(Blurt.id).where(Blurt.author_id == owner_id)
    await session.execute(
        delete(BlurtFelt).where(BlurtFelt.reader_id == owner_id, BlurtFelt.blurt_id.in_(own))
    )
    await session.execute(
        delete(BlurtReport).where(BlurtReport.reader_id == owner_id, BlurtReport.blurt_id.in_(own))
    )
    await _copy(
        session,
        HiddenPerson,
        select(_id(owner_id), HiddenPerson.person_id).where(
            HiddenPerson.reader_id == guest_id, HiddenPerson.person_id != owner_id
        ),
    )
    # Whoever hid the guest does not want to see them under another name either
    await _copy(
        session,
        HiddenPerson,
        select(HiddenPerson.reader_id, _id(owner_id)).where(
            HiddenPerson.person_id == guest_id, HiddenPerson.reader_id != owner_id
        ),
    )


async def _fill_settings(session: AsyncSession, guest_id: UUID, owner_id: UUID) -> None:
    """Only what is empty in the journal of the email."""
    guest = (await session.scalars(select(Reader).where(Reader.id == guest_id))).one()
    await session.execute(
        update(Reader)
        .where(Reader.id == owner_id)
        .values(
            language=func.coalesce(Reader.language, guest.language),
            script=func.coalesce(Reader.script, guest.script),
            voice=func.coalesce(Reader.voice, guest.voice),
        )
    )
    columns = [
        Profile.name,
        Profile.line,
        Profile.card_colours,
        Profile.card_picture,
    ]
    new = insert(Profile).from_select(
        ["reader_id", "name", "line", "card_colours", "card_picture"],
        select(_id(owner_id), *columns).where(Profile.reader_id == guest_id),
    )
    await session.execute(
        new.on_conflict_do_update(
            index_elements=[Profile.reader_id],
            set_={
                Profile.name: func.coalesce(func.nullif(Profile.name, ""), new.excluded.name),
                Profile.line: func.coalesce(func.nullif(Profile.line, ""), new.excluded.line),
                Profile.card_colours: func.coalesce(
                    Profile.card_colours, new.excluded.card_colours
                ),
            },
        )
    )


async def _free_client_ids(
    session: AsyncSession,
    parent: InstrumentedAttribute[UUID],
    client_id: InstrumentedAttribute[str],
    own_id: InstrumentedAttribute[UUID],
    old: UUID,
    new: UUID,
) -> None:
    """The app makes these up, so two are hardly ever the same. If they are, keep both things."""
    table = parent.class_
    other = aliased(table)
    taken = select(getattr(other, client_id.key)).where(getattr(other, parent.key) == new)
    await session.execute(
        update(table)
        .where(parent == old, client_id.in_(taken))
        .values({client_id: cast(own_id, String)})
    )


async def _copy(session: AsyncSession, table: type[Any], rows: Select[*tuple[Any, ...]]) -> None:
    """Rows with the owner in place of the guest. One that they have already stays as it is. The
    guest's own go together with the guest."""
    names = [column.name for column in table.__table__.columns]
    await session.execute(insert(table).from_select(names, rows).on_conflict_do_nothing())


def _id(reader_id: UUID) -> Any:
    return literal(reader_id, Reader.id.type)
