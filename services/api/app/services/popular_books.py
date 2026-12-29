"""Books for someone who does not know where to start.

First come the ones that people talk about in Blurts, and then well-known ones. We picked those by
hand, because the most read ones on Open Library are nearly all American. The
titles are ours too: there, "The Little Prince" is "Le petit prince". Each cover is of the same
book, but not always the one that a search shows: some of those are blank or in another language.
"""

from collections.abc import Sequence

from app.repositories.books import SharedBook
from app.services.book_search import same_author, title_key


def _book(title: str, author: str, work: int, cover: int) -> SharedBook:
    return SharedBook(
        title=title,
        author=author,
        cover_url=f"https://covers.openlibrary.org/b/id/{cover}-M.jpg",
        catalogue_id=f"/works/OL{work}W",
    )


# Indian ones and others take turns, because a phone shows only the first few
PICKED = (
    _book("Malgudi Days", "R. K. Narayan", 20718447, 9400361),
    _book("Atomic Habits", "James Clear", 17930368, 12539702),
    _book("Godan", "Premchand", 10498373, 6931630),
    _book("The Alchemist", "Paulo Coelho", 796465, 7414780),
    _book("Wings of Fire", "A. P. J. Abdul Kalam", 1037811, 9153819),
    _book("Harry Potter and the Philosopher's Stone", "J. K. Rowling", 82563, 15155833),
    _book("Ponniyin Selvan", "Kalki", 15677384, 6690539),
    _book("The Psychology of Money", "Morgan Housel", 21640039, 10389354),
    _book("The White Tiger", "Aravind Adiga", 21502115, 10497892),
    _book("The Little Prince", "Antoine de Saint-Exupéry", 10263, 8676440),
    _book("Wise and Otherwise", "Sudha Murty", 13683225, 10795720),
    _book("Ikigai", "Héctor García", 19714233, 11300391),
    _book("Pather Panchali", "Bibhutibhushan Bandyopadhyay", 8640095, 6975329),
    _book("The Midnight Library", "Matt Haig", 20965973, 10313767),
    _book("Chemmeen", "Thakazhi Sivasankara Pillai", 8114771, 15246165),
    _book("Pride and Prejudice", "Jane Austen", 66554, 14665299),
    _book("Five Point Someone", "Chetan Bhagat", 5762090, 6832129),
    _book("The Kite Runner", "Khaled Hosseini", 5781992, 14846827),
    _book("The Complete Adventures of Feluda", "Satyajit Ray", 1041277, 106410),
    _book("The Hobbit", "J. R. R. Tolkien", 27482, 15773032),
)

PICKED_IDS = [book.catalogue_id for book in PICKED if book.catalogue_id]


def find_all(talked_about: Sequence[SharedBook] = ()) -> Sequence[SharedBook]:
    """Always as many as we picked, and each with a cover."""
    first = [book for book in talked_about if book.cover_url]
    others = [book for book in PICKED if not any(_is_same(book, one) for one in first)]
    return [*first, *others][: len(PICKED)]


def find(catalogue_id: str) -> SharedBook | None:
    return next((book for book in PICKED if book.catalogue_id == catalogue_id), None)


def _is_same(one: SharedBook, other: SharedBook) -> bool:
    """Also if the catalogue has it more than once."""
    if one.catalogue_id == other.catalogue_id:
        return True
    return title_key(one.title) == title_key(other.title) and same_author(one.author, other.author)
