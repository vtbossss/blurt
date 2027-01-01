"""Our own list of books: quick, forgiving, and it grows with each search."""

import asyncio
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import NullPool
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import create_async_engine

from app.clients import open_library
from app.clients.open_library import OpenLibrary
from app.core.settings import load_settings
from app.main import app
from app.repositories import catalogue
from app.repositories.database import create_sessions
from app.services import book_list
from app.services.book_search import BookSearch
from app.services.words import likeness, plain_words
from tests.people import run

pytestmark = pytest.mark.usefixtures("tables")

DOWN = httpx2.ConnectError("down")
SHELF: list[tuple[str, str, int]] = [
    ("Atomic Habits", "James Clear", 90_000),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", 40_000),
    ("Harry Potter and the Chamber of Secrets", "J. K. Rowling", 20_000),
    ("Harry Potter and the Goblet of Fire", "J. K. Rowling", 19_000),
    ("The Hard Thing About Hard Things", "Ben Horowitz", 15_000),
    ("Har", "Nobody Known", 0),
    ("An Astronaut's Guide to Life on Earth", "Chris Hadfield", 900),
    ("The Alchemist", "Paulo Coelho", 30_000),
    ("The Alchemist", "Ben Jonson", 40),
    ("Godan", "Premchand", 300),
    ("गोदान", "प्रेमचन्द", 80),
    ("காதல்", "சுஜாதா", 5),
    ("The Psychology of Money", "Morgan Housel", 60_000),
    ("Three Men in a Boat (to say nothing of the dog)", "Jerome K. Jerome", 700),
]


def work(number: int, title: str, author: str | None, readers: int = 0, **more: object) -> Any:
    book = {"key": f"/works/OL{number}W", "title": title, "readinglog_count": readers} | more
    return book | ({"author_name": [author]} if author else {})


def found(*works: object) -> httpx2.Response:
    return httpx2.Response(200, json={"docs": works})


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(open_library, "SECONDS_BETWEEN", 0)
    run("DELETE FROM catalogue")
    run("DELETE FROM refreshes")
    with TestClient(app) as test_client:
        token = test_client.post("/v1/readers").json()["token"]
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    run("DELETE FROM catalogue")
    run("DELETE FROM refreshes")


def open_library_says(*answers: httpx2.Response | Exception) -> list[str]:
    """Then it is down. Returns what it was asked."""
    asked: list[str] = []
    left = iter(answers)

    def answer(request: httpx2.Request) -> httpx2.Response:
        asked.append(request.url.params["q"])
        said = next(left, DOWN)
        if isinstance(said, Exception):
            raise said
        return said

    library = OpenLibrary(httpx2.MockTransport(answer))
    app.state.book_search = BookSearch(library, app.state.sessions)
    return asked


@pytest.fixture
def shelf(client: TestClient) -> None:
    """Some books of our own, from one search that found them all."""
    open_library_says(found(*(work(n, *book) for n, book in enumerate(SHELF, 1))))
    client.get("/v1/books/search", params={"q": "everything"})
    assert run("SELECT count(*) FROM catalogue")[0][0] == len(SHELF)


def titles(client: TestClient, q: str) -> list[str]:
    response = client.get("/v1/books/search", params={"q": q})
    assert response.status_code == 200, response.text
    return [book["title"] for book in response.json()]


@pytest.mark.usefixtures("shelf")
def test_three_letters_are_enough(client: TestClient) -> None:
    asked = open_library_says()

    assert titles(client, "har")[:3] == [
        "Harry Potter and the Philosopher's Stone",
        "Harry Potter and the Chamber of Secrets",
        "Harry Potter and the Goblet of Fire",
    ]
    # Ours were enough, so nobody waits for Open Library
    assert asked == []


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize("typed", ["harrypotter", "HarryPotterAndThe", "harry pot", "potter harry"])
def test_spaces_and_order_do_not_matter(client: TestClient, typed: str) -> None:
    asked = open_library_says()

    assert len(titles(client, typed)) == 3
    assert asked == []


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize(
    ("typed", "first"),
    [
        ("Atomic Habits", "Atomic Habits"),
        ("ATOMIC  habits ", "Atomic Habits"),
        ("the alchemist", "The Alchemist"),
        ("alchemist", "The Alchemist"),
        ("गोदान", "गोदान"),
        ("காதல்", "காதல்"),
        ("astronauts guide to life on earth", "An Astronaut's Guide to Life on Earth"),
    ],
)
def test_an_exact_title_needs_nobody_else(client: TestClient, typed: str, first: str) -> None:
    asked = open_library_says()

    assert titles(client, typed)[0] == first
    assert asked == []


@pytest.mark.usefixtures("shelf")
def test_the_popular_one_comes_first(client: TestClient) -> None:
    open_library_says()

    response = client.get("/v1/books/search", params={"q": "alchemist"})

    assert [book["author"] for book in response.json()] == ["Paulo Coelho", "Ben Jonson"]


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize("answers", [[], [found(), found()]])
@pytest.mark.parametrize(
    ("typed", "first"),
    [
        ("atomik habits", "Atomic Habits"),
        ("hary poter", "Harry Potter and the Philosopher's Stone"),
        ("the alkemist", "The Alchemist"),
        ("psychology of mony", "The Psychology of Money"),
        ("premchnd", "Godan"),
        ("astronomers guide to life on earth", "An Astronaut's Guide to Life on Earth"),
        ("गोदन", "गोदान"),
    ],
)
def test_a_small_mistake_is_forgiven(
    client: TestClient, typed: str, first: str, answers: list[httpx2.Response]
) -> None:
    """Also when Open Library is down."""
    open_library_says(*answers)

    assert titles(client, typed)[0] == first


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize("answers", [[], [found(), found()]])
def test_a_book_with_the_same_mistake_does_not_come_first(
    client: TestClient, answers: list[httpx2.Response]
) -> None:
    """On the live server, "hary poter" once gave a planner for 2022 first."""
    planner = "Daily Planner 2022 - Hary Poter"
    open_library_says(found(work(99, planner, "Nobody Known", 1)))
    client.get("/v1/books/search", params={"q": "planner"})
    open_library_says(*answers)

    shown = titles(client, "hary poter")

    assert shown[0] == "Harry Potter and the Philosopher's Stone"
    # Someone may still mean it
    assert planner in shown


@pytest.mark.usefixtures("shelf")
def test_a_title_with_exactly_the_same_mistake_does_not_hide_the_real_book(
    client: TestClient,
) -> None:
    """Open Library has "Pride and predjudice" too. After the first search, it was in our list, and
    the next person did not find the real one."""
    open_library_says(found(work(99, "The Alchmist", "Nobody Known", 2)))
    client.get("/v1/books/search", params={"q": "nobody"})
    asked = open_library_says()

    # Paulo Coelho's, the one with the mistake, and then Ben Jonson's, which few people read
    assert titles(client, "the alchmist") == ["The Alchemist", "The Alchmist", "The Alchemist"]
    # Our own list is enough for this, so it stays quick
    assert asked == []


@pytest.mark.usefixtures("shelf")
def test_what_they_typed_comes_before_a_popular_book_that_looks_like_it(client: TestClient) -> None:
    open_library_says(found(work(99, "Atomik Aztex", "Sesshu Foster", 200)))
    client.get("/v1/books/search", params={"q": "aztex"})
    open_library_says(found(), found())

    assert titles(client, "atomik")[:2] == ["Atomik Aztex", "Atomic Habits"]


@pytest.mark.usefixtures("shelf")
def test_the_right_words_come_before_words_that_look_like_them(client: TestClient) -> None:
    """They typed "cook" and mean it, although "book" looks like it and has more readers."""
    cookbooks = [work(n, f"Harry Potter Cooking {n}", "Nobody Known", 20) for n in (97, 98)]
    open_library_says(found(*cookbooks, work(99, "Harry Potter Poster Book", "Warner", 900)))
    client.get("/v1/books/search", params={"q": "warner"})
    open_library_says(found(), found())

    assert titles(client, "harry potter cook") == [
        "Harry Potter Cooking 97",
        "Harry Potter Cooking 98",
        "Harry Potter Poster Book",
    ]


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize("ours", [True, False])
def test_far_off_words_do_not_count_when_a_book_has_the_typed_ones(
    client: TestClient, ours: bool
) -> None:
    """On the live server, "reverse centaurs" also gave a book by the "Central Computer" agency."""
    right = work(98, "The Reverse Centaur\u2019s Guide to Life After AI", "Cory Doctorow", 20)
    wrong = work(99, "Reverse Engineering", "Central Computer Agency", 1)
    open_library_says(found(wrong, *([right] if ours else [])))
    client.get("/v1/books/search", params={"q": "computer"})
    # The word is in a chapter of this one, so only Open Library knows why it fits
    chapter = work(97, "Enshittification", "Cory Doctorow", 53)
    open_library_says(found(right, chapter))

    assert titles(client, "reverse centaurs") == [
        "The Reverse Centaur\u2019s Guide to Life After AI",
        "Enshittification",
    ]


@pytest.mark.usefixtures("shelf")
@pytest.mark.parametrize("typed", ["zzzz nothing", "qwerty", "habits of xylophones"])
def test_nonsense_finds_nothing(client: TestClient, typed: str) -> None:
    open_library_says(found(), found())

    assert titles(client, typed) == []


@pytest.mark.usefixtures("shelf")
def test_a_title_and_its_author_together(client: TestClient) -> None:
    open_library_says()

    assert titles(client, "godan prem") == ["Godan"]
    assert titles(client, "jonson alchemist") == ["The Alchemist"]


def test_what_open_library_finds_is_kept_for_everyone(client: TestClient) -> None:
    asked = open_library_says(found(work(1, "Raag Darbari", "Shrilal Shukla", 7, cover_i=5)))
    first = client.get("/v1/books/search", params={"q": "raag darbari"}).json()

    other = client.post("/v1/readers").json()["token"]
    again = client.get(
        "/v1/books/search",
        params={"q": "Raag Darbari"},
        headers={"Authorization": f"Bearer {other}"},
    )

    assert first == again.json()
    assert len(asked) == 1


def test_nothing_about_the_search_is_kept(client: TestClient) -> None:
    open_library_says(found(work(1, "Raag Darbari", "Shrilal Shukla")))

    client.get("/v1/books/search", params={"q": "my secret search"})

    [book] = run("SELECT * FROM catalogue")
    assert set(book._mapping) == {
        "catalogue_id",
        "title",
        "other_titles",
        "author",
        "cover_url",
        "readers",
        "editions",
        "pages",
        "title_words",
        "words",
    }
    assert "secret" not in str(book)


def test_what_fits_comes_first_and_no_book_twice(client: TestClient) -> None:
    open_library_says(found(work(1, "Godan", "Premchand", 300)))
    titles(client, "something else")
    open_library_says(
        found(
            work(2, "Godan", "Munshi Premchand", 5, cover_i=9),
            work(3, "Godan : a novel", "Premchand"),
            work(4, "GODAN", "Prem Chand.", 2),
            work(5, "Godan", "Gubaan"),
        )
    )

    response = client.get("/v1/books/search", params={"q": "godan novel"}).json()

    # "Godan" by the same writer once, in the copy with a cover
    assert [(book["title"], book["author"]) for book in response] == [
        ("Godan : a novel", "Premchand"),
        ("Godan", "Munshi Premchand"),
        ("Godan", "Gubaan"),
    ]


@pytest.mark.parametrize(
    ("one", "other", "shown"),
    [
        ("Chris Hadfield", "HADFIELD", 1),
        ("Premchand", "Munshi Prem Chand", 1),
        ("Fyodor Dostoevsky", "Leo Tolstoy", 2),
        # Too short to be sure
        ("Lee", "Leena Krohn", 2),
    ],
)
def test_one_writer_with_two_names(client: TestClient, one: str, other: str, shown: int) -> None:
    open_library_says(found(work(1, "The Book", one), work(2, "Book", other)))

    assert len(titles(client, "a book")) == shown


def test_a_book_is_brought_up_to_date(client: TestClient) -> None:
    open_library_says(
        found(work(1, "Goddan", "Premchand")), found(work(1, "Godan", "Premchand", 9, cover_i=4))
    )

    titles(client, "first")
    titles(client, "second")

    [book] = run("SELECT * FROM catalogue")
    assert (book.title, book.readers, book.words) == ("Godan", 9, " godan premchand godan ")


def test_a_full_list_only_updates(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(book_list, "MAX_BOOKS", 1)
    open_library_says(
        found(work(1, "One", "A")), found(work(1, "One!", "A", 5), work(2, "Two", "B"))
    )

    titles(client, "first")
    # The reader still gets both
    assert titles(client, "second") == ["One!", "Two"]

    assert [book.title for book in run("SELECT title FROM catalogue")] == ["One!"]


def test_a_problem_with_our_list_never_loses_the_search(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(*_: object, **__: object) -> None:
        raise OperationalError("", {}, Exception("down"))

    monkeypatch.setattr(catalogue, "save", fail)
    open_library_says(found(work(1, "One", "A")))

    assert titles(client, "first") == ["One"]


def test_many_people_search_at_the_same_moment(client: TestClient) -> None:
    books = [work(n, f"Book {n}", "A", n) for n in range(1, 40)]

    def answer(request: httpx2.Request) -> httpx2.Response:
        # In another order each time
        turn = len(request.url.params["q"])
        return found(*(books[turn:] + books[:turn])[:: 1 if turn % 2 else -1])

    library = OpenLibrary(httpx2.MockTransport(answer))
    app.state.book_search = BookSearch(library, app.state.sessions)

    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(lambda n: titles(client, "zz" + "z" * n), range(1, 25)))

    assert all(len(answer) == 10 for answer in answers)
    assert run("SELECT count(*) FROM catalogue")[0][0] == 39


def refresh(*failing: str) -> tuple[bool, list[tuple[str, str]]]:
    """Get the popular books. Pages of what is `failing` do not come."""
    asked: list[tuple[str, str]] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        params = request.url.params
        asked.append((params["q"], params["page"]))
        assert params["sort"] == "readinglog"
        # Their other titles come only on small pages
        assert (params["limit"], params.get("lang")) in {("250", "en"), ("1000", None)}
        assert ("editions.title" in params["fields"]) == (params["limit"] == "250")
        if any(name in params["q"] for name in failing):
            return httpx2.Response(503)
        return found(work(len(asked), f"Book {len(asked)}", "A", 60))

    async def run_it() -> bool:
        library = OpenLibrary(httpx2.MockTransport(answer))
        try:
            return await book_list.refresh(library, app.state.sessions)
        finally:
            await library.close()

    return asyncio.run(run_it()), asked


@pytest.mark.usefixtures("client")
def test_the_popular_books_are_filled_in(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.state, "sessions", fresh_sessions())

    done, asked = refresh()

    assert done
    assert len(asked) == 40 + 59 + 5 * 10
    assert asked[0] == ("readinglog_count:[20 TO *]", "1")
    assert ("language:ori", "4") in asked
    assert run("SELECT count(*) FROM catalogue")[0][0] == len(asked)
    [saved] = run("SELECT * FROM refreshes")
    assert datetime.now(UTC) - saved.done_at < timedelta(minutes=1)


@pytest.mark.usefixtures("client")
def test_the_books_that_we_picked_come_first() -> None:
    """Some of them are not popular enough on Open Library to come with the others."""
    asked: list[str] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        asked.append(request.url.params["q"])
        return found(work(7, "Malgudi Days", "R. K. Narayan", number_of_pages_median=246))

    async def run_it() -> None:
        library = OpenLibrary(httpx2.MockTransport(answer))
        await book_list.refresh(library, fresh_sessions(), ["/works/OL7W", "/works/OL8W"])
        await library.close()

    asyncio.run(run_it())

    assert asked[0] == "key:/works/OL7W OR key:/works/OL8W"
    assert run("SELECT pages FROM catalogue")[0].pages == 246


@pytest.mark.parametrize(
    ("given", "kept"), [(322, 322), (None, None), (3, None), (99_999, None), ("many", None)]
)
def test_odd_numbers_of_pages_are_left_out(
    client: TestClient, given: object, kept: int | None
) -> None:
    library = OpenLibrary(
        httpx2.MockTransport(lambda _: found(work(7, "X", "A", number_of_pages_median=given)))
    )

    async def search() -> list[open_library.CatalogueBook]:
        try:
            return await library.search("x")
        finally:
            await library.close()

    # The book itself is still there
    [book] = asyncio.run(search())
    assert book.pages == kept


@pytest.mark.usefixtures("client")
def test_a_number_of_pages_is_never_forgotten() -> None:
    known = open_library.CatalogueBook("X", "A", None, "/works/OL7W", 1, pages=322)
    keep(known)

    keep(replace(known, pages=None))
    assert run("SELECT pages FROM catalogue")[0].pages == 322
    keep(replace(known, pages=310))
    assert run("SELECT pages FROM catalogue")[0].pages == 310


def keep(*books: open_library.CatalogueBook) -> None:
    asyncio.run(book_list.save(fresh_sessions(), books))


def translated(number: int, title: str, other: str | None, author: str, readers: int = 0) -> Any:
    return open_library.CatalogueBook(
        title, author, None, f"/works/OL{number}W", 1, readers, translated=other
    )


ALCHEMIST = translated(1, "O Alquimista", "The Alchemist", "Paulo Coelho", 10_985)


@pytest.mark.parametrize(
    ("typed", "shown"),
    [
        ("the alchemist", "The Alchemist"),
        ("alchem", "The Alchemist"),
        ("the alkemist", "The Alchemist"),
        ("coelho", "The Alchemist"),
        ("o alquimista", "O Alquimista"),
    ],
)
def test_a_translated_book_shows_the_title_they_typed(
    client: TestClient, typed: str, shown: str
) -> None:
    """Open Library lists it only as "O Alquimista"."""
    open_library_says(found(), found())
    keep(ALCHEMIST, translated(2, "The Alchemist, 1612", None, "Ben Jonson", 768))

    assert titles(client, typed)[0] == shown


def test_a_book_is_found_in_each_language(client: TestClient) -> None:
    open_library_says()
    stone = "Harry Potter and the Philosopher's Stone"
    for other in ("हैरी पॉटर और पारस पत्थर", "ஹாரி பாட்டர்"):
        keep(translated(1, stone, other, "J. K. Rowling", 40_000))
    # A normal search gives only the first title, and must not take the others away
    keep(translated(1, stone, None, "J. K. Rowling", 40_001))

    for typed, shown in (
        ("हैरी पॉ", "हैरी पॉटर और पारस पत्थर"),
        ("ஹாரி", "ஹாரி பாட்டர்"),
        ("harry", stone),
    ):
        assert titles(client, typed) == [shown]


def test_a_longer_name_is_not_a_translation(client: TestClient) -> None:
    open_library_says()
    keep(translated(1, "Twisted Love", "Twisted Love (Collector's Edition)", "Ana Huang"))

    assert titles(client, "twisted") == ["Twisted Love"]
    assert run("SELECT other_titles FROM catalogue")[0][0] == []


def test_words_inside_a_book_come_last(client: TestClient) -> None:
    """Open Library also finds books that only mention it. They came before the right one."""
    keep(translated(1, "The Psychology of Money", None, "Morgan Housel", 17_000))
    odd = [work(n, f"Booby trapped {n}", "June Marshall") for n in (2, 3, 4)]
    open_library_says(found(*odd))

    assert titles(client, "psychology of mony")[0] == "The Psychology of Money"
    # They still show, because Open Library may know something that we do not
    assert len(titles(client, "psychology of mony")) == 4


@pytest.mark.usefixtures("client")
def test_a_few_missing_pages_are_fine_but_not_many(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app.state, "sessions", fresh_sessions())

    assert refresh("language:tam")[0] is True
    run("DELETE FROM refreshes")
    assert refresh("readinglog_count")[0] is False
    # So it is tried again later
    assert run("SELECT 1 FROM refreshes") == []


def fresh_sessions() -> Any:
    """For another event loop than the app's."""
    return create_sessions(create_async_engine(load_settings().sqlalchemy_url, poolclass=NullPool))


@pytest.mark.parametrize(
    ("days", "last", "refreshed"),
    [
        (7, None, True),
        (7, timedelta(days=8), True),
        (7, timedelta(days=6), False),
        (1, timedelta(days=2), True),
        # Off
        (0, None, False),
    ],
)
@pytest.mark.usefixtures("client")
def test_it_refreshes_as_often_as_we_choose(
    monkeypatch: pytest.MonkeyPatch, days: int, last: timedelta | None, refreshed: bool
) -> None:
    if last:
        done_at = datetime.now(UTC) - last
        run("INSERT INTO refreshes VALUES (:name, :at)", name=book_list.NAME, at=done_at)
    done = 0

    async def count(*_: object) -> bool:
        nonlocal done
        done += 1
        return True

    monkeypatch.setattr(book_list, "refresh", count)

    async def a_moment() -> None:
        library = OpenLibrary(httpx2.MockTransport(lambda _: found()))
        waiting = book_list.refresh_when_old(library, fresh_sessions(), days)
        try:
            await asyncio.wait_for(waiting, 0.5)
        except TimeoutError:
            assert days
        await library.close()

    asyncio.run(a_moment())

    assert done == refreshed


@pytest.mark.parametrize(
    ("text", "words"),
    [
        ("The White  Tiger.", "the white tiger"),
        ("Astronaut's Guide", "astronauts guide"),
        ("Astronaut\u2019s Guide", "astronauts guide"),
        ("Godāna: a novel", "godana a novel"),
        ("Catch-22", "catch 22"),
        ("क़ाल", "क़ाल"),
        ("50% off_%", "50 off"),
    ],
)
def test_only_the_letters_matter(text: str, words: str) -> None:
    assert plain_words(text) == plain_words(words)
    assert not set(plain_words(text)) & set("%_'.:")


def test_every_typed_word_must_be_there() -> None:
    assert likeness("hary poter", "harry potter and the stone") > 0.8
    assert likeness("hary poter zzzz", "harry potter and the stone") == 0
    assert likeness("", "harry") == 0
    # Alone, half a likeness is not enough
    assert likeness("aarachar", "holes louis sachar") == 0
