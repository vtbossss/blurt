"""Our own list of books that anyone may search for."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, any_, exists, func, literal, select, text
from sqlalchemy.dialects.postgresql import insert

from app.repositories.database import Sessions
from app.repositories.tables import CatalogueBook, Refresh

# Far below what we accept in the end. It only keeps the list that we look at short
LOOKS_ALIKE = 0.35


@dataclass(frozen=True)
class NewBook:
    catalogue_id: str
    title: str
    other_titles: list[str]
    author: str
    cover_url: str | None
    readers: int
    editions: int
    pages: int | None


# Every title in plain words, and all of it with the author. The services know how
type InWords = Callable[[NewBook], tuple[list[str], str]]


async def save(
    sessions: Sessions, books: Sequence[NewBook], *, in_words: InWords, at_most: int
) -> None:
    """Add books, and bring the ones we have up to date. A full list only updates."""
    # Always in the same order, so two searches at the same moment never block each other
    ids = sorted({book.catalogue_id for book in books})
    new = {book.catalogue_id: book for book in books}
    async with sessions.begin() as session:
        known = select(CatalogueBook).where(CatalogueBook.catalogue_id.in_(ids))
        ordered = known.order_by(CatalogueBook.catalogue_id).with_for_update()
        ours = {book.catalogue_id: book for book in await session.scalars(ordered)}
        count = await session.scalar(select(func.count()).select_from(CatalogueBook)) or 0
        room = at_most - count
        rows = []
        for catalogue_id in ids:
            if catalogue_id not in ours:
                if room <= 0:
                    continue
                room -= 1
            book = _together(new[catalogue_id], ours.get(catalogue_id))
            title_words, words = in_words(book)
            rows.append(vars(book) | {"title_words": title_words, "words": words})
        if not rows:
            return
        query = insert(CatalogueBook)
        changes = {name: query.excluded[name] for name in rows[0] if name != "catalogue_id"}
        await session.execute(
            query.on_conflict_do_update(index_elements=[CatalogueBook.catalogue_id], set_=changes),
            rows,
        )


async def find_starting(sessions: Sessions, typed: str, *, at_most: int) -> Sequence[CatalogueBook]:
    """Books where each typed word starts a word of a title or the author. The exact title first,
    and then the most read."""
    query = select(CatalogueBook).order_by(
        (literal(typed) == any_(CatalogueBook.title_words)).desc(),
        CatalogueBook.readers.desc(),
        CatalogueBook.catalogue_id,
    )
    for word in typed.split():
        # Only letters and numbers, so nothing in it means something special here
        query = query.where(CatalogueBook.words.like(f"% {word}%"))
    return await _find(sessions, query.limit(at_most))


async def find_alike(sessions: Sessions, typed: str, *, at_most: int) -> Sequence[CatalogueBook]:
    """Books with words that look like the typed ones."""
    how_much = func.word_similarity(typed, CatalogueBook.words)
    query = (
        select(CatalogueBook)
        .where(CatalogueBook.words.op("%>")(typed))
        .order_by(how_much.desc(), CatalogueBook.readers.desc(), CatalogueBook.catalogue_id)
    )
    return await _find(sessions, query.limit(at_most))


async def find_by_ids(sessions: Sessions, ids: Sequence[str]) -> dict[str, CatalogueBook]:
    query = select(CatalogueBook).where(CatalogueBook.catalogue_id.in_(ids))
    async with sessions() as session:
        return {book.catalogue_id: book for book in await session.scalars(query)}


async def has_cover(sessions: Sessions, url: str) -> bool:
    """If one of our books has this cover."""
    async with sessions() as session:
        return bool(await session.scalar(select(exists().where(CatalogueBook.cover_url == url))))


async def find_refresh(sessions: Sessions, name: str) -> datetime | None:
    async with sessions() as session:
        return await session.scalar(select(Refresh.done_at).where(Refresh.name == name))


async def save_refresh(sessions: Sessions, name: str) -> None:
    done = insert(Refresh).values(name=name, done_at=func.now())
    async with sessions.begin() as session:
        await session.execute(
            done.on_conflict_do_update(index_elements=[Refresh.name], set_={"done_at": func.now()})
        )


def _together(new: NewBook, ours: CatalogueBook | None) -> NewBook:
    """Keeps every title that we have learned, because a normal search only gives the first one."""
    if ours is None:
        return new
    known, given = [ours.title, *ours.other_titles], [new.title, *new.other_titles]
    if set(known) & set(given):
        title, others = ours.title, [*known, *given]
    else:
        # Someone corrected its title there
        title, others = new.title, [*ours.other_titles, *given]
    return NewBook(
        catalogue_id=new.catalogue_id,
        title=title,
        other_titles=[one for one in dict.fromkeys(others) if one != title],
        author=new.author,
        cover_url=new.cover_url or ours.cover_url,
        readers=max(new.readers, ours.readers),
        editions=max(new.editions, ours.editions),
        pages=new.pages or ours.pages,
    )


async def _find(sessions: Sessions, query: Select[CatalogueBook]) -> Sequence[CatalogueBook]:
    async with sessions.begin() as session:
        await session.execute(
            text("SELECT set_config('pg_trgm.word_similarity_threshold', :least, true)"),
            {"least": str(LOOKS_ALIKE)},
        )
        return (await session.scalars(query)).all()
