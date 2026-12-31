import asyncio
import logging
from collections.abc import Callable, Iterator

import httpx2
import pytest
from fastapi.testclient import TestClient
from starlette.types import Message

from app.clients import open_library
from app.clients.open_library import CatalogueBook, Gone, OpenLibrary
from app.core.settings import load_settings
from app.main import app
from app.services import book_search
from app.services.book_search import BookSearch
from tests.people import run

pytestmark = pytest.mark.usefixtures("tables")

type Answer = httpx2.Response | Exception


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """A guest who already has a token."""
    monkeypatch.setattr(open_library, "SECONDS_BETWEEN", 0)
    run("DELETE FROM catalogue")
    with TestClient(app) as test_client:
        token = test_client.post("/v1/readers").json()["token"]
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client


def swap_in(handler: Callable[[httpx2.Request], httpx2.Response]) -> None:
    app.state.book_search = BookSearch(
        OpenLibrary(httpx2.MockTransport(handler)), app.state.sessions
    )


def answer_with(*answers: Answer) -> list[httpx2.Request]:
    """Swap in a fake Open Library that gives these answers in order. Returns what it was sent."""
    sent: list[httpx2.Request] = []
    left = iter(answers)

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        answer = next(left)
        if isinstance(answer, Exception):
            raise answer
        return answer

    swap_in(handler)
    return sent


def found(*works: object) -> httpx2.Response:
    return httpx2.Response(200, json={"numFound": len(works), "docs": works})


def work(
    title: str = "Godan",
    author: str | None = "Premchand",
    number: int = 1,
    cover: int | None = None,
    editions: int = 1,
) -> dict[str, object]:
    """A book the way Open Library sends it. It leaves out what it does not know."""
    book: dict[str, object] = {
        "key": f"/works/OL{number}W",
        "title": title,
        "edition_count": editions,
    }
    if author is not None:
        book["author_name"] = [author, "A Translator"]
    if cover is not None:
        book["cover_i"] = cover
    return book


def search(client: TestClient, q: str = "Godan") -> list[dict[str, str | None]]:
    response = client.get("/v1/books/search", params={"q": q})
    assert response.status_code == 200
    matches: list[dict[str, str | None]] = response.json()
    return matches


def assert_unavailable(client: TestClient, q: str) -> None:
    """Nobody should think that the book does not exist."""
    response = client.get("/v1/books/search", params={"q": q})
    error = response.json()["error"]
    assert (response.status_code, error["code"], error["retry"]) == (
        503,
        "search_unavailable",
        True,
    )


def test_a_search_gives_matches(client: TestClient) -> None:
    sent = answer_with(found(work(cover=12069261), work("गोदान", "प्रेमचन्द", 2)))

    assert search(client) == [
        {
            "title": "Godan",
            "author": "Premchand",
            "cover_url": "https://covers.openlibrary.org/b/id/12069261-M.jpg",
            "catalogue_id": "/works/OL1W",
        },
        {
            "title": "गोदान",
            "author": "प्रेमचन्द",
            "cover_url": None,
            "catalogue_id": "/works/OL2W",
        },
    ]
    assert str(sent[0].url).startswith("https://openlibrary.org/search.json?q=godan&")


def test_open_library_learns_nothing_about_the_reader(client: TestClient) -> None:
    sent = answer_with(found(work()))

    search(client)

    assert sent[0].headers["User-Agent"] == "Blurt"
    assert "authorization" not in sent[0].headers
    assert set(sent[0].url.params) == {"q", "fields", "limit"}
    assert run("SELECT count(*) FROM catalogue")[0][0] == 1


def test_the_same_book_is_shown_once_in_its_best_copy(client: TestClient) -> None:
    answer_with(
        found(
            work("The White Tiger", "Aravind Adiga", 1, cover=5, editions=2),
            work("White Tiger", "Kylie Chan", 2),
            work("The white  tiger.", "Aravind Adiga", 3, cover=6, editions=11),
            work("The White Tiger", "Aravind Adiga", 4, editions=50),
        )
    )

    assert [match["catalogue_id"] for match in search(client, "white tiger")] == [
        "/works/OL3W",
        "/works/OL2W",
    ]


def test_accents_do_not_matter_but_indian_vowels_do(client: TestClient) -> None:
    answer_with(
        found(
            work("Godāna", number=1),
            work("Godana", number=2),
            work("काल", number=3),
            work("कल", number=4),
        )
    )

    assert [match["title"] for match in search(client)] == ["Godāna", "काल", "कल"]


def test_books_without_an_author_are_left_out(client: TestClient) -> None:
    answer_with(found(work(author=None), work(number=2)))

    assert [match["catalogue_id"] for match in search(client)] == ["/works/OL2W"]


def test_books_with_a_very_long_title_are_left_out(client: TestClient) -> None:
    """They could not be added, so do not offer them."""
    answer_with(found(work("x" * 501), work("x" * 500, number=2)))

    assert [match["catalogue_id"] for match in search(client)] == ["/works/OL2W"]


def test_at_most_10_matches(client: TestClient) -> None:
    answer_with(found(*(work(f"Book {number}", number=number) for number in range(30))))

    assert len(search(client)) == 10


def test_a_half_typed_word_needs_only_one_turn(client: TestClient) -> None:
    sent = answer_with(found(work("Atomic Habits", "James Clear")))

    assert [match["title"] for match in search(client, "atomic hab")] == ["Atomic Habits"]
    assert [request.url.params["q"] for request in sent] == ["atomic (hab OR hab*)"]


@pytest.mark.parametrize(
    ("typed", "asked"),
    [
        ("godan", ["godan", "godan*"]),
        # Only with the star, Open Library misses this book
        ("sleeping on jupiter", ["sleeping on (jupiter OR jupiter*)"]),
        # With a star after so few letters, Open Library takes more than 8 seconds
        ("harry p", ["harry p", "harry"]),
        ("man", ["man"]),
        ("it e", ["it e"]),
        ("fahrenheit 451", ["fahrenheit 451"]),
    ],
)
def test_what_we_ask_when_nothing_is_found(
    client: TestClient, typed: str, asked: list[str]
) -> None:
    sent = answer_with(*[found()] * len(asked))

    assert search(client, typed) == []
    assert [request.url.params["q"] for request in sent] == asked


def test_a_found_book_needs_no_second_try(client: TestClient) -> None:
    sent = answer_with(found(work()))

    search(client)

    assert len(sent) == 1


@pytest.mark.parametrize(
    ("typed", "asked"),
    [
        ("What If?", "what if"),
        ("title:Godan", "title (godan OR godan*)"),
        ("Godan -Premchand", "godan (premchand OR premchand*)"),
        # With a star, Open Library finds other books, or none
        ("Catch-22", "catch-22"),
        ("1984", "1984"),
        ("C++ Primer", "c++ (primer OR primer*)"),
        ("  Raag   Darbari ", "raag (darbari OR darbari*)"),
        ("गुनाहों का देवता", "गुनाहों का (देवता OR देवता*)"),
    ],
)
def test_only_the_words_count(client: TestClient, typed: str, asked: str) -> None:
    sent = answer_with(found(work()))

    search(client, typed)

    assert sent[0].url.params["q"] == asked


@pytest.mark.parametrize("typed", ["a", "It", "???", "   "])
def test_too_little_to_search_for_finds_nothing(client: TestClient, typed: str) -> None:
    sent = answer_with()

    assert search(client, typed) == []
    assert sent == []


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.ConnectError("down"),
        httpx2.ReadTimeout("slow"),
        httpx2.Response(503),
        httpx2.Response(429, json={"error": "too many"}),
        httpx2.Response(302, headers={"Location": "https://elsewhere.example"}),
        httpx2.Response(200, text="<html>Back soon</html>"),
        httpx2.Response(200, json=["odd"]),
        httpx2.Response(200, json={"error": "odd"}),
        httpx2.Response(200, json={"docs": None}),
    ],
)
def test_the_app_knows_when_open_library_fails(
    client: TestClient, caplog: pytest.LogCaptureFixture, answer: Answer
) -> None:
    sent = answer_with(answer, found(work()))

    assert_unavailable(client, "secret diary")
    assert len(sent) == 1
    assert "Open Library did not help" in caplog.text

    # A failure is not remembered, so searching again works
    assert len(search(client, "secret diary")) == 1


def test_the_app_knows_when_open_library_is_too_slow(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(book_search, "WAIT_SECONDS", 0.05)

    async def handler(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(30)
        return found(work())

    app.state.book_search = BookSearch(
        OpenLibrary(httpx2.MockTransport(handler)), app.state.sessions
    )

    assert_unavailable(client, "Godan")
    assert "too slow" in caplog.text


def test_odd_books_do_not_spoil_the_others(client: TestClient) -> None:
    answer_with(
        found(
            None,
            "text",
            {"title": "No ID", "author_name": ["Someone"]},
            {"key": "/works/OL2W", "author_name": ["Someone"]},
            {"key": "/authors/OL3A", "title": "A person", "author_name": ["Someone"]},
            {"key": "/works/OL4W", "title": "Odd names", "author_name": "Someone"},
            work("Go\ndan ", number=5, cover=-1),
        )
    )

    assert search(client) == [
        {
            "title": "Go dan",
            "author": "Premchand",
            "cover_url": None,
            "catalogue_id": "/works/OL5W",
        }
    ]


def test_the_same_search_is_remembered(client: TestClient) -> None:
    sent = answer_with(found(work()))

    assert search(client, "Godan") == search(client, " godan ")
    assert len(sent) == 1


def test_searches_are_forgotten_after_an_hour(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Not what they typed, so our own list does not answer it
    sent = answer_with(found(work("Other")), found(work("Other")))
    now = 1000.0
    monkeypatch.setattr(book_search, "monotonic", lambda: now)

    search(client)
    now += 60 * 60 - 1
    search(client)
    assert len(sent) == 1
    now += 1
    search(client)
    assert len(sent) == 2


def test_only_so_many_searches_are_remembered(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(book_search, "REMEMBER_AT_MOST", 2)
    sent = answer_with(*(found(work()) for _ in range(4)))

    for typed in ("first", "second", "third", "third", "first"):
        search(client, typed)

    assert [request.url.params["q"] for request in sent] == ["first", "second", "third", "first"]


def test_searches_take_turns(monkeypatch: pytest.MonkeyPatch) -> None:
    """Open Library allows one a second, for all our readers together."""
    monkeypatch.setattr(open_library, "SECONDS_BETWEEN", 0.1)
    times: list[float] = []

    def handler(_: httpx2.Request) -> httpx2.Response:
        times.append(asyncio.get_running_loop().time())
        return found(work())

    async def search_together() -> None:
        library = OpenLibrary(httpx2.MockTransport(handler))
        await asyncio.gather(*(library.search("godan") for _ in range(3)))
        await library.close()

    asyncio.run(search_together())

    assert times[1] - times[0] >= 0.09
    assert times[2] - times[1] >= 0.09


def test_a_search_that_nobody_waits_for_gives_its_turn_away(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Someone types a book that we do not have. Each pause starts a search, and the app hangs up on
    the one before. All of them stood in the line, so the newest one waited until it gave up."""
    monkeypatch.setattr(open_library, "SECONDS_BETWEEN", 0.1)
    monkeypatch.setattr(book_search, "WAIT_SECONDS", 0.5)
    run("DELETE FROM catalogue")
    typed = [f"zorba{'x' * more}" for more in range(8)]
    sent: list[str] = []
    newest = ""

    def handler(request: httpx2.Request) -> httpx2.Response:
        words = request.url.params["q"]
        sent.append(words)
        # Found only with the second question, which is one more turn
        return found(work("Zorba")) if words.endswith("*") else found()

    def gone_from(words: str) -> Gone:
        async def gone() -> bool:
            return words != newest

        return gone

    async def type_it() -> list[list[CatalogueBook]]:
        nonlocal newest
        searches = []
        for words in typed:
            newest = words
            searches.append(asyncio.create_task(books.search(words, gone_from(words))))
            await asyncio.sleep(0.05)
        return await asyncio.gather(*searches)

    with TestClient(app) as client:
        books = BookSearch(OpenLibrary(httpx2.MockTransport(handler)), app.state.sessions)
        assert client.portal
        answers = client.portal.call(type_it)

    assert [book.title for book in answers[-1]] == ["Zorba"]
    assert sent[-2:] == [typed[-1], f"{typed[-1]}*"]
    assert len(sent) < len(typed)


def test_the_server_notices_when_the_app_hangs_up(client: TestClient) -> None:
    sent = answer_with(found(work()))
    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/v1/books/search",
        "query_string": b"q=godan",
        "headers": [(b"authorization", client.headers["Authorization"].encode())],
        "client": ("testclient", 50000),
        "server": ("testserver", 80),
    }

    async def hung_up() -> Message:
        return {"type": "http.disconnect"}

    async def nobody_listens(_: Message) -> None:
        pass

    assert client.portal
    client.portal.call(app, scope, hung_up, nobody_listens)

    assert sent == []
    assert [book["title"] for book in search(client)] == ["Godan"]


@pytest.mark.parametrize(
    ("email", "name", "wait"),
    [("", "Blurt", 0.2), ("a@example.org", "Blurt (a@example.org)", 0.05)],
)
def test_open_library_allows_more_when_it_can_write_to_us(
    monkeypatch: pytest.MonkeyPatch, email: str, name: str, wait: float
) -> None:
    monkeypatch.setattr(open_library, "SECONDS_BETWEEN", 0.2)
    monkeypatch.setattr(open_library, "SECONDS_BETWEEN_WITH_EMAIL", 0.05)
    times: list[float] = []
    names: list[str] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        times.append(asyncio.get_running_loop().time())
        names.append(request.headers["User-Agent"])
        return found(work())

    async def search_twice() -> None:
        library = OpenLibrary(httpx2.MockTransport(handler), email=email)
        await asyncio.gather(library.search("godan"), library.search("godan"))
        await library.close()

    asyncio.run(search_twice())

    assert names == [name, name]
    assert wait * 0.9 <= times[1] - times[0] < wait + 0.1


@pytest.mark.parametrize("wrong", ["secret", "secret@home", "a@example.org)\r\nX: secret", "@"])
def test_a_wrong_email_is_refused_and_never_shown(
    monkeypatch: pytest.MonkeyPatch, wrong: str
) -> None:
    monkeypatch.setenv("OPEN_LIBRARY_EMAIL", wrong)

    with pytest.raises(RuntimeError, match="OPEN_LIBRARY_EMAIL") as error:
        load_settings()

    assert "secret" not in str(error.value)


@pytest.mark.parametrize("answer", [found(work()), httpx2.ConnectError("secret diary")])
def test_searches_are_never_logged(
    client: TestClient, caplog: pytest.LogCaptureFixture, answer: Answer
) -> None:
    caplog.set_level(logging.INFO)
    answer_with(answer)

    client.get("/v1/books/search", params={"q": "secret diary"})

    assert "secret" not in caplog.text
    assert "secret" not in str(run("SELECT * FROM catalogue"))


@pytest.mark.parametrize("q", [None, "", "x" * 201])
def test_a_missing_or_very_long_search_is_refused(client: TestClient, q: str | None) -> None:
    response = client.get("/v1/books/search", params={} if q is None else {"q": q})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"
    assert response.json()["error"]["message"] == "Something is missing or wrong: q."
