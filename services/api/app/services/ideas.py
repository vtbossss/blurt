"""What some well-known books teach, so that we can compare it with what a reader understood.

Sarvam does not know books well enough and makes things up. So we give it the ideas, in our own
words, and it only has to match. No novels: "the book also says" would give away the story.
"""

import json
from dataclasses import dataclass
from pathlib import Path

from app.services.book_search import same_author, title_key


@dataclass(frozen=True)
class Idea:
    # About how much of the book they have read by then. Rough
    percent: int
    what: str


@dataclass(frozen=True)
class IdeaList:
    authors: tuple[str, ...]
    ideas: tuple[Idea, ...]


def _read_lists() -> dict[str, IdeaList]:
    """Each under all of its titles."""
    lists = {}
    for book in json.loads((Path(__file__).parent / "book_ideas.json").read_text("utf-8")):
        ideas = tuple(Idea(percent, what) for percent, what in book["ideas"])
        for title in book["titles"]:
            lists[title_key(title)] = IdeaList(tuple(book["authors"]), ideas)
    return lists


LISTS = _read_lists()


def find_list(title: str, author: str) -> IdeaList | None:
    """Someone who added a book by hand may not know who wrote it. Then the title must do."""
    book = LISTS.get(title_key(title))
    if book and (not author or any(same_author(author, one) for one in book.authors)):
        return book
    return None
