from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text

from app.core.settings import load_settings
from app.main import app
from app.services import books

pytestmark = pytest.mark.usefixtures("tables")

GODAN = {
    "title": "Godan",
    "author": "Premchand",
    "cover_url": "https://covers.openlibrary.org/b/id/12069261-M.jpg",
    "catalogue_id": "/works/OL26112603W",
}
BY_HAND = {"title": "ചെമ്മീൻ", "author": "തകഴി"}


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def database() -> Iterator[Engine]:
    engine = create_engine(load_settings().sqlalchemy_url)
    yield engine
    engine.dispose()


type Headers = dict[str, str]


def new_reader(client: TestClient) -> Headers:
    return {"Authorization": f"Bearer {client.post('/v1/readers').json()['token']}"}


@pytest.fixture
def reader(client: TestClient) -> Headers:
    return new_reader(client)


def add(client: TestClient, reader: Headers, book: dict[str, Any], status: int = 201) -> Any:
    response = client.post("/v1/books", headers=reader, json=book)
    assert response.status_code == status, response.text
    return response.json()


def titles(client: TestClient, reader: Headers) -> list[str]:
    response = client.get("/v1/books", headers=reader)
    assert response.status_code == 200
    return [book["title"] for book in response.json()]


def test_a_new_reader_has_no_books(client: TestClient, reader: Headers) -> None:
    assert titles(client, reader) == []


def test_a_book_from_a_search_is_saved(client: TestClient, reader: Headers) -> None:
    saved = add(client, reader, GODAN)

    assert saved == {
        "id": saved["id"],
        **GODAN,
        "last_chapter": None,
        "percent": None,
        "at_least": None,
        "page": None,
        "pages": None,
        "last_read_at": None,
        "entry_count": 0,
        "hidden_from_friends": False,
    }
    assert client.get("/v1/books", headers=reader).json() == [saved]


def test_a_book_added_by_hand_has_no_cover_or_catalogue_id(
    client: TestClient, reader: Headers
) -> None:
    saved = add(client, reader, BY_HAND)

    assert (saved["title"], saved["author"]) == (BY_HAND["title"], BY_HAND["author"])
    assert saved["cover_url"] is None
    assert saved["catalogue_id"] is None


@pytest.mark.parametrize("body", [{}, {"author": ""}, {"author": "  "}])
def test_some_people_do_not_know_the_author(
    client: TestClient, reader: Headers, body: dict[str, str]
) -> None:
    saved = add(client, reader, {"title": "Dadi's old book"} | body)

    assert saved["author"] == ""
    assert add(client, reader, {"title": "dadi's old book"}, status=200) == saved
    # With an author it can be another book
    add(client, reader, {"title": "Dadi's old book", "author": "Someone"})


def test_the_same_catalogue_id_is_the_same_book(client: TestClient, reader: Headers) -> None:
    first = add(client, reader, GODAN)

    again = add(client, reader, GODAN | {"title": "Godaan", "cover_url": None}, status=200)

    # Nothing about it changes
    assert again == first
    assert titles(client, reader) == ["Godan"]


@pytest.mark.parametrize(
    ("first", "again"),
    [
        (BY_HAND, BY_HAND),
        (
            {"title": "Raag Darbari", "author": "Shrilal Shukla"},
            {"title": "  raag  DARBARI ", "author": "shrilal\nshukla"},
        ),
        # The same letters, typed as one character and as two
        ({"title": "Caf\u00e9", "author": "A"}, {"title": "Cafe\u0301", "author": "A"}),
    ],
)
def test_the_same_book_typed_again_is_the_same_book(
    client: TestClient, reader: Headers, first: dict[str, str], again: dict[str, str]
) -> None:
    saved = add(client, reader, first)

    assert add(client, reader, again, status=200) == saved


def test_different_books_stay_apart(client: TestClient, reader: Headers) -> None:
    add(client, reader, GODAN)
    add(client, reader, GODAN | {"catalogue_id": "/works/OL10498373W"})
    add(client, reader, {"title": "काल", "author": "A"})
    add(client, reader, {"title": "कल", "author": "A"})
    add(client, reader, {"title": "कल", "author": "B"})

    assert len(titles(client, reader)) == 5


def test_two_taps_at_the_same_moment_save_one_book(client: TestClient, reader: Headers) -> None:
    with ThreadPoolExecutor(8) as pool:
        answers = list(
            pool.map(lambda _: client.post("/v1/books", headers=reader, json=GODAN), range(8))
        )

    assert sorted(answer.status_code for answer in answers) == [200] * 7 + [201]
    assert len({answer.json()["id"] for answer in answers}) == 1


def test_readers_only_see_their_own_books(client: TestClient, reader: Headers) -> None:
    other = new_reader(client)
    mine = add(client, reader, GODAN)

    assert titles(client, other) == []
    theirs = add(client, other, GODAN)
    assert theirs["id"] != mine["id"]
    assert client.get("/v1/books", headers=reader).json() == [mine]


def test_the_last_read_book_comes_first(
    client: TestClient, reader: Headers, database: Engine
) -> None:
    for title in ("Read today", "Read last week", "Just added"):
        add(client, reader, {"title": title, "author": "A"})
    assert titles(client, reader) == ["Just added", "Read last week", "Read today"]

    now = datetime.now(UTC)
    with database.begin() as connection:
        for title, when in (
            ("Read today", now + timedelta(minutes=1)),
            ("Read last week", now - timedelta(days=7)),
        ):
            connection.execute(
                text("UPDATE books SET last_read_at = :when WHERE title = :title"),
                {"when": when, "title": title},
            )

    # A book that was just added counts as new, so it is not lost under old ones
    assert titles(client, reader) == ["Read today", "Just added", "Read last week"]


def test_a_book_can_be_hidden_from_friends_and_shown_again(
    client: TestClient, reader: Headers
) -> None:
    saved = add(client, reader, GODAN)
    address = f"/v1/books/{saved['id']}"

    for hidden in (True, True, False):
        response = client.patch(address, headers=reader, json={"hidden_from_friends": hidden})
        assert response.status_code == 200
        assert response.json() == saved | {"hidden_from_friends": hidden}
        assert client.get("/v1/books", headers=reader).json() == [response.json()]


def test_changing_nothing_about_a_book_changes_nothing(client: TestClient, reader: Headers) -> None:
    saved = add(client, reader, GODAN)
    address = f"/v1/books/{saved['id']}"
    client.patch(address, headers=reader, json={"hidden_from_friends": True})

    for body in ({}, {"title": "Another"}):
        response = client.patch(address, headers=reader, json=body)
        assert response.json() == saved | {"hidden_from_friends": True}


def test_only_its_reader_can_hide_a_book(client: TestClient, reader: Headers) -> None:
    saved = add(client, reader, GODAN)

    response = client.patch(
        f"/v1/books/{saved['id']}", headers=new_reader(client), json={"hidden_from_friends": True}
    )

    assert response.status_code == 404
    assert client.get("/v1/books", headers=reader).json() == [saved]


def test_titles_are_tidied(client: TestClient, reader: Headers) -> None:
    saved = add(client, reader, {"title": " The \n White\u0000 Tiger ", "author": "A.  Adiga"})

    assert (saved["title"], saved["author"]) == ("The White Tiger", "A. Adiga")


def test_a_very_long_title_can_be_saved(client: TestClient, reader: Headers) -> None:
    title = "".join(chr(0x20000 + number) for number in range(500))

    assert add(client, reader, {"title": title, "author": title})["title"] == title


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"title": None}, "title"),
        ({"title": ""}, "title"),
        ({"title": " \u0000 "}, "title"),
        ({"title": "x" * 501}, "title"),
        ({"author": "x" * 501}, "author"),
        ({"author": None}, "author"),
        ({"cover_url": "https://elsewhere.example/b/id/1-M.jpg"}, "cover_url"),
        ({"cover_url": "https://covers.openlibrary.org.evil.example/b/id/1-M.jpg"}, "cover_url"),
        ({"cover_url": "javascript:alert(1)"}, "cover_url"),
        ({"catalogue_id": ""}, "catalogue_id"),
        ({"catalogue_id": "/works/OL1W\n"}, "catalogue_id"),
        ({"catalogue_id": "/authors/OL1A"}, "catalogue_id"),
    ],
)
def test_wrong_input_is_refused(
    client: TestClient, reader: Headers, change: dict[str, Any], field: str
) -> None:
    body = add(client, reader, GODAN | change, status=422)

    assert body["error"]["code"] == "invalid_input"
    assert body["error"]["message"] == f"Something is missing or wrong: {field}."
    assert titles(client, reader) == []


def test_broken_characters_are_refused(client: TestClient, reader: Headers) -> None:
    response = client.post(
        "/v1/books",
        headers=reader | {"Content-Type": "application/json"},
        content=rb'{"title": "\ud800", "author": "A"}',
    )

    assert response.status_code == 422


def test_deleting_a_reader_deletes_their_books(
    client: TestClient, reader: Headers, database: Engine
) -> None:
    book_id = add(client, reader, GODAN)["id"]
    find = text("SELECT count(*) FROM books WHERE id = :id")

    with database.begin() as connection:
        connection.execute(
            text("DELETE FROM readers WHERE id = (SELECT reader_id FROM books WHERE id = :id)"),
            {"id": book_id},
        )
        assert connection.scalar(find, {"id": book_id}) == 0


def test_nobody_can_fill_our_database_with_books(
    client: TestClient, reader: Headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(books, "MAX_BOOKS", 2)
    add(client, reader, GODAN)
    add(client, reader, BY_HAND)

    refused = add(client, reader, {"title": "One more", "author": "Someone"}, status=422)

    assert refused["error"]["code"] == "invalid_input"
    assert "2 books" in refused["error"]["message"]
    assert len(titles(client, reader)) == 2
    # A book they already have is still fine, and so are other readers
    add(client, reader, GODAN, status=200)
    add(client, new_reader(client), GODAN)
