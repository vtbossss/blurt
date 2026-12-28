"""Our own copies of the covers that people look at."""

import asyncio
from collections.abc import Callable, Iterator
from pathlib import Path
from time import monotonic, sleep
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.clients.covers import MAX_BYTES, CoverClient, CoverFailed
from app.core.settings import load_settings
from app.main import app
from app.schemas import cover
from app.schemas.cover import number_in, to_ours, to_theirs
from app.services import covers

pytestmark = pytest.mark.usefixtures("tables")

PICTURE = b"\xff\xd8\xff" + b"a cover" * 100
OURS = "https://blurt.example/api/v1/covers"
THEIRS = "https://covers.openlibrary.org/b/id/{}-M.jpg"
ARCHIVE = "https://archive.org/download/m_covers_0015/m_covers_0015_15.zip/7.jpg"

type Answer = Callable[[httpx2.Request], httpx2.Response]


def run(query: str, **values: object) -> None:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        connection.execute(text(query), values)
    engine.dispose()


def picture(_: httpx2.Request) -> httpx2.Response:
    return httpx2.Response(200, content=PICTURE)


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("COVERS_FOLDER", str(tmp_path))
    monkeypatch.setattr(cover, "OURS", OURS)
    run("DELETE FROM catalogue")
    with TestClient(app) as test_client:
        token = test_client.post("/v1/readers").json()["token"]
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    run("DELETE FROM catalogue")


def open_library(answer: Answer = picture) -> list[int]:
    """Swap in a fake Open Library. Returns the covers it was asked for."""
    asked: list[int] = []

    def note(request: httpx2.Request) -> httpx2.Response:
        if number := number_in(str(request.url.copy_with(query=None))):
            asked.append(number)
        return answer(request)

    app.state.covers._client = CoverClient(httpx2.MockTransport(note))
    return asked


def know(*numbers: int) -> None:
    """Puts books with these covers in our own list."""
    for number in numbers:
        run(
            "INSERT INTO catalogue (catalogue_id, title, other_titles, author, cover_url, readers,"
            " editions, title_words, words) VALUES (:id, CAST(:title AS varchar), '{}', 'Someone',"
            " :url, 9, 1, ARRAY[CAST(:title AS varchar)], :words)",
            id=f"/works/OL{number}W",
            title=f"story {number}",
            url=THEIRS.format(number),
            words=f" story {number} someone ",
        )


def show(client: TestClient, number: object) -> httpx2.Response:
    response: httpx2.Response = client.get(f"/v1/covers/{number}.jpg", follow_redirects=False)
    return response


def is_sent_on(response: httpx2.Response, number: int) -> bool:
    return (response.status_code, response.headers["location"]) == (302, THEIRS.format(number))


def test_the_first_person_waits_and_the_next_does_not(client: TestClient, tmp_path: Path) -> None:
    asked = open_library()
    know(7)

    first, second = show(client, 7), show(client, 7)

    for response in (first, second):
        assert (response.status_code, response.content) == (200, PICTURE)
        assert response.headers["content-type"] == "image/jpeg"
        # So a phone never asks twice
        assert "immutable" in response.headers["cache-control"]
    assert asked == [7]
    assert [path.name for path in tmp_path.iterdir()] == ["7.jpg"]


def test_it_needs_no_token(client: TestClient) -> None:
    open_library()
    know(7)
    client.headers.pop("Authorization")

    assert show(client, 7).status_code == 200


def test_covers_leave_no_rows_on_the_dashboard(client: TestClient) -> None:
    open_library()
    know(7)
    run("DELETE FROM requests")
    show(client, 7)

    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM requests")) == 0
    engine.dispose()


def test_only_covers_of_our_books_are_kept(client: TestClient, tmp_path: Path) -> None:
    """Or a stranger could fill our disk with all of Open Library."""
    asked = open_library()

    assert is_sent_on(show(client, 8), 8)
    assert asked == []
    assert list(tmp_path.iterdir()) == []


def test_a_book_in_a_journal_counts_as_ours(client: TestClient) -> None:
    open_library()
    book = {"title": "Old one", "author": "A", "cover_url": THEIRS.format(9)}
    assert client.post("/v1/books", json=book).status_code == 201

    assert show(client, 9).status_code == 200


@pytest.mark.parametrize(
    "answer",
    [
        lambda _: httpx2.Response(404),
        lambda _: httpx2.Response(503),
        lambda _: httpx2.Response(200, content=b"<html>"),
        lambda _: httpx2.Response(200, content=PICTURE + b"a" * MAX_BYTES),
        lambda _: httpx2.Response(302, headers={"Location": "https://evil.example/7.jpg"}),
        lambda _: httpx2.Response(302, headers={"Location": "http://archive.org/7.jpg"}),
        lambda _: httpx2.Response(302, headers={"Location": "https://notarchive.org/7.jpg"}),
        lambda request: httpx2.Response(302, headers={"Location": str(request.url)}),
    ],
    ids=["missing", "down", "no picture", "huge", "elsewhere", "not secure", "alike", "circles"],
)
def test_without_a_copy_the_phone_goes_to_open_library(
    client: TestClient, tmp_path: Path, answer: Answer
) -> None:
    asked = open_library(answer)
    know(7)

    first, second = show(client, 7), show(client, 7)

    assert is_sent_on(first, 7) and is_sent_on(second, 7)
    # Or the phone would remember it, and never ask us again
    assert first.headers["cache-control"] == "no-store"
    # We do not try again for an hour
    assert len(set(asked)) == 1 and len(asked) <= 5
    assert list(tmp_path.iterdir()) == []


def test_we_follow_open_library_to_the_archive() -> None:
    def answer(request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "covers.openlibrary.org":
            assert request.url.params["default"] == "false"
            return httpx2.Response(302, headers={"Location": ARCHIVE})
        assert str(request.url) == ARCHIVE
        return httpx2.Response(200, content=PICTURE)

    async def get() -> bytes:
        client = CoverClient(httpx2.MockTransport(answer))
        try:
            return await client.get(7)
        finally:
            await client.close()

    assert asyncio.run(get()) == PICTURE


def test_a_slow_one_is_kept_for_the_next_person(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(covers, "WAIT_SECONDS", 0.05)

    def slow(_: httpx2.Request) -> httpx2.Response:
        sleep(0.3)
        return httpx2.Response(200, content=PICTURE)

    asked = open_library(slow)
    know(7)

    assert is_sent_on(show(client, 7), 7)
    wait_for(lambda: show(client, 7).status_code == 200)
    assert asked == [7]


def wait_for(done: Callable[[], bool]) -> None:
    until = monotonic() + 5
    while not done():
        assert monotonic() < until
        sleep(0.02)


def test_a_search_fetches_the_covers_before_the_phone_asks(
    client: TestClient, tmp_path: Path
) -> None:
    asked = open_library()
    know(1, 2, 3)

    found = client.get("/v1/books/search", params={"q": "story"}).json()

    assert {book["cover_url"] for book in found} == {f"{OURS}/{n}.jpg" for n in (1, 2, 3)}
    wait_for(lambda: len(list(tmp_path.glob("*.jpg"))) == 3)
    for number in (1, 2, 3):
        assert show(client, number).content == PICTURE
    assert sorted(asked) == [1, 2, 3]


def test_the_popular_books_have_their_covers_ready(client: TestClient, tmp_path: Path) -> None:
    """Also those that are not in our own list, because we chose some of them by hand."""
    asked = open_library()

    urls = [book["cover_url"] for book in client.get("/v1/books/popular").json()]

    assert all(url.startswith(f"{OURS}/") for url in urls)
    numbers = [url.removeprefix(f"{OURS}/").removesuffix(".jpg") for url in urls]
    assert [show(client, number).status_code for number in numbers] == [200] * 20
    assert sorted(asked) == sorted(map(int, numbers))
    assert len(list(tmp_path.glob("*.jpg"))) == 20


def test_the_app_can_send_back_what_it_got(client: TestClient) -> None:
    open_library()
    know(5)
    [match] = client.get("/v1/books/search", params={"q": "story 5"}).json()

    book = client.post("/v1/books", json=match).json()

    assert book["cover_url"] == f"{OURS}/5.jpg"
    assert client.get("/v1/books").json()[0]["cover_url"] == f"{OURS}/5.jpg"
    # In the database, it stays Open Library's. So we can change our address, or stop keeping copies
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as connection:
        query = text("SELECT cover_url FROM books WHERE id = :id")
        assert connection.scalar(query, {"id": book["id"]}) == THEIRS.format(5)
    engine.dispose()


@pytest.mark.parametrize(
    "url",
    [
        f"{OURS}/../5.jpg",
        f"{OURS}/5.png",
        f"{OURS}/x.jpg",
        f"{OURS}/5.jpg?a=b",
        "https://evil.example/5.jpg",
        THEIRS.format(5) + "\n",
    ],
)
def test_no_other_address_gets_in(client: TestClient, url: str) -> None:
    book = {"title": str(uuid4()), "author": "A", "cover_url": url}

    assert client.post("/v1/books", json=book).status_code == 422


@pytest.mark.parametrize("number", ["0", "-1", "abc", "1" * 13, "..%2f..%2fetc"])
def test_a_wrong_number_is_refused(client: TestClient, number: str) -> None:
    asked = open_library()

    assert show(client, number).status_code in {404, 422}
    assert asked == []


def test_too_many_new_covers_go_to_open_library(client: TestClient) -> None:
    """One address cannot make us work without end. Covers that we have never count."""
    asked = open_library()
    know(1, 2)
    assert show(client, 1).status_code == 200
    app.state.speed._requests = 0

    assert is_sent_on(show(client, 2), 2)
    assert show(client, 1).status_code == 200
    assert asked == [1]


def test_without_a_folder_nothing_changes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = open_library()
    know(5)
    app.state.covers._folder = None
    monkeypatch.setattr(cover, "OURS", "")

    [match] = client.get("/v1/books/search", params={"q": "story 5"}).json()

    assert match["cover_url"] == THEIRS.format(5)
    assert is_sent_on(show(client, 5), 5)
    assert asked == []


def test_addresses_change_both_ways(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cover, "OURS", OURS)

    assert to_ours(THEIRS.format(12)) == f"{OURS}/12.jpg"
    assert to_theirs(f"{OURS}/12.jpg") == THEIRS.format(12)
    # A book without a cover, and anything that we do not know
    odd: list[Any] = [None, "", "https://covers.openlibrary.org/b/id/x-M.jpg"]
    assert [to_ours(url) for url in odd] == odd
    assert [to_theirs(url) for url in odd] == odd


def test_the_kind_of_problem_never_holds_an_address() -> None:
    def broken(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("https://covers.openlibrary.org/b/id/7-M.jpg")

    async def get() -> None:
        client = CoverClient(httpx2.MockTransport(broken))
        try:
            await client.get(7)
        finally:
            await client.close()

    with pytest.raises(CoverFailed, match=r"^ConnectError$"):
        asyncio.run(get())
