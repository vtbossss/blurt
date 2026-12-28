"""Phrases that readers pin to their own page."""

import logging
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text

from app.core.settings import load_settings
from app.main import app
from app.services import pins

pytestmark = pytest.mark.usefixtures("tables")

GODAN = {"title": "Godan", "author": "Premchand"}
COW = "A cow is a wish."

type Headers = dict[str, str]


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


def new_reader(client: TestClient) -> Headers:
    return {"Authorization": f"Bearer {client.post('/v1/readers').json()['token']}"}


@pytest.fixture
def reader(client: TestClient) -> Headers:
    return new_reader(client)


def add_entry(client: TestClient, reader: Headers, book: dict[str, str] = GODAN) -> Any:
    """With the free fake Sarvam."""
    book_id = client.post("/v1/books", headers=reader, json=book).json()["id"]
    response = client.post(
        f"/v1/books/{book_id}/entries",
        headers=reader,
        data={"text": "He lied to her.", "client_id": str(uuid4())},
    )
    assert response.status_code == 201
    return response.json()


def pin(client: TestClient, reader: Headers, status: int = 201, **body: object) -> Any:
    response = client.post(
        "/v1/pins", headers=reader, json={"client_id": str(uuid4()), "text": COW} | body
    )
    assert response.status_code == status, response.text
    return response.json()


def pinned(client: TestClient, reader: Headers) -> list[Any]:
    response = client.get("/v1/pins", headers=reader)
    assert response.status_code == 200
    found: list[Any] = response.json()
    return found


def test_a_typed_phrase_needs_no_book(client: TestClient, reader: Headers) -> None:
    saved = pin(client, reader, client_id="7c1e")

    assert saved == {
        "id": saved["id"],
        "client_id": "7c1e",
        "text": COW,
        "book_id": None,
        "book_title": None,
        "book_author": None,
        "entry_id": None,
        "created_at": saved["created_at"],
    }
    assert pinned(client, reader) == [saved]


def test_a_phrase_from_the_journal_knows_its_book(client: TestClient, reader: Headers) -> None:
    entry = add_entry(client, reader)

    saved = pin(client, reader, entry_id=entry["id"])

    assert (saved["entry_id"], saved["book_id"]) == (entry["id"], entry["book_id"])
    assert (saved["book_title"], saved["book_author"]) == ("Godan", "Premchand")
    # The app may send the book too
    again = pin(client, reader, entry_id=entry["id"], book_id=entry["book_id"])
    assert again["book_id"] == entry["book_id"]


def test_the_title_comes_from_their_own_book(client: TestClient, reader: Headers) -> None:
    book_id = add_entry(client, reader)["book_id"]

    saved = pin(client, reader, book_id=book_id, book_title="Something else", book_author="Someone")

    assert (saved["book_title"], saved["book_author"]) == ("Godan", "Premchand")
    assert saved["entry_id"] is None


def test_a_book_that_is_not_on_the_shelf_can_be_named(client: TestClient, reader: Headers) -> None:
    """The sample book is only on the device, so the app sends its name without an ID."""
    saved = pin(client, reader, book_title="Panchatantra", book_author="Vishnu Sharma")

    assert (saved["book_title"], saved["book_id"]) == ("Panchatantra", None)


def test_the_newest_comes_first(client: TestClient, reader: Headers) -> None:
    for words in ("one", "two", "three"):
        pin(client, reader, text=words)

    assert [saved["text"] for saved in pinned(client, reader)] == ["three", "two", "one"]


def test_sent_twice_it_is_saved_once(client: TestClient, reader: Headers) -> None:
    body = {"client_id": "same", "text": COW}
    with ThreadPoolExecutor(8) as pool:
        answers = list(
            pool.map(lambda _: client.post("/v1/pins", headers=reader, json=body), range(8))
        )

    assert sorted(answer.status_code for answer in answers) == [200] * 7 + [201]
    assert len({answer.json()["id"] for answer in answers}) == 1
    # Another reader's app may choose the same name
    assert pin(client, new_reader(client), client_id="same")


def test_the_words_can_be_changed(client: TestClient, reader: Headers) -> None:
    entry = add_entry(client, reader)
    saved = pin(client, reader, entry_id=entry["id"])

    response = client.patch(
        f"/v1/pins/{saved['id']}",
        headers=reader,
        json={"text": " Better \n words ", "entry_id": None, "book_title": "No"},
    )

    assert response.status_code == 200
    assert response.json() == saved | {"text": "Better words"}
    assert pinned(client, reader) == [saved | {"text": "Better words"}]


def test_a_pin_can_be_taken_away_and_the_entry_stays(client: TestClient, reader: Headers) -> None:
    entry = add_entry(client, reader)
    saved = pin(client, reader, entry_id=entry["id"])
    address = f"/v1/pins/{saved['id']}"

    first, second = (client.delete(address, headers=reader) for _ in range(2))

    assert (first.status_code, first.content) == (204, b"")
    assert (second.status_code, second.json()["error"]["code"]) == (404, "not_found")
    assert pinned(client, reader) == []
    entries = client.get(f"/v1/books/{entry['book_id']}/entries", headers=reader).json()
    assert entries == [entry]


def test_correcting_an_entry_does_not_change_its_pin(client: TestClient, reader: Headers) -> None:
    entry = add_entry(client, reader)
    saved = pin(client, reader, text="He lied to her.", entry_id=entry["id"])

    client.patch(f"/v1/entries/{entry['id']}", headers=reader, json={"takeaways": ["He did not."]})

    assert pinned(client, reader) == [saved]


def test_deleting_an_entry_deletes_only_its_pins(client: TestClient, reader: Headers) -> None:
    entry, other = add_entry(client, reader), add_entry(client, reader)
    pin(client, reader, text="gone", entry_id=entry["id"])
    pin(client, reader, text="gone too", entry_id=entry["id"])
    pin(client, reader, text="stays", entry_id=other["id"])
    pin(client, reader, text="typed", book_id=entry["book_id"])

    assert client.delete(f"/v1/entries/{entry['id']}", headers=reader).status_code == 204

    assert [saved["text"] for saved in pinned(client, reader)] == ["typed", "stays"]
    assert run("SELECT 1 FROM pins WHERE text LIKE 'gone%'") == []


def test_other_readers_cannot_see_change_or_delete_my_pins(
    client: TestClient, reader: Headers
) -> None:
    saved = pin(client, reader)
    other = new_reader(client)
    address = f"/v1/pins/{saved['id']}"

    for response in (
        client.patch(address, headers=other, json={"text": "Mine"}),
        client.delete(address, headers=other),
    ):
        assert (response.status_code, response.json()["error"]["code"]) == (404, "not_found")
    assert pinned(client, other) == []
    assert pinned(client, reader) == [saved]


def test_only_their_own_books_and_entries_can_be_pinned(
    client: TestClient, reader: Headers
) -> None:
    theirs = add_entry(client, new_reader(client))
    mine = add_entry(client, reader)
    another = add_entry(client, reader, {"title": "Another", "author": "Someone"})

    for body in (
        {"entry_id": theirs["id"]},
        {"book_id": theirs["book_id"]},
        {"entry_id": str(uuid4())},
        # The entry is about another book
        {"entry_id": mine["id"], "book_id": another["book_id"]},
    ):
        assert pin(client, reader, status=404, **body)["error"]["code"] == "not_found"
    assert pinned(client, reader) == []


@pytest.mark.parametrize("letter", ["x", "अ", "ଅ"])
def test_letters_are_counted_and_not_bytes(
    client: TestClient, reader: Headers, letter: str
) -> None:
    assert pin(client, reader, text=f" {letter * 200} ")["text"] == letter * 200


@pytest.mark.parametrize(
    ("body", "wrong"),
    [
        ({"text": ""}, "text"),
        ({"text": " \n "}, "text"),
        ({"text": "x" * 201}, "text"),
        ({"client_id": "a b"}, "client_id"),
        # The sample book is only on the device
        ({"entry_id": "sample-1"}, "entry_id"),
        ({"book_id": "sample"}, "book_id"),
        ({"book_title": " "}, "book_title"),
    ],
)
def test_wrong_input_is_refused(
    client: TestClient, reader: Headers, body: dict[str, Any], wrong: str
) -> None:
    refused = pin(client, reader, status=422, **body)

    assert refused["error"]["code"] == "invalid_input"
    assert refused["error"]["message"] == f"Something is missing or wrong: {wrong}."
    assert pinned(client, reader) == []


def test_nobody_can_fill_our_database_with_pins(
    client: TestClient, reader: Headers, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(pins, "MAX_PINS", 2)
    pin(client, reader, client_id="first")
    pin(client, reader)

    refused = pin(client, reader, status=422)

    assert "2 phrases" in refused["error"]["message"]
    assert len(pinned(client, reader)) == 2
    # One that is already there is still fine
    pin(client, reader, status=200, client_id="first")


@pytest.mark.parametrize(("method", "path"), [("GET", ""), ("POST", ""), ("DELETE", f"/{uuid4()}")])
def test_pins_need_a_token(client: TestClient, method: str, path: str) -> None:
    assert client.request(method, f"/v1/pins{path}").status_code == 401


def test_the_words_are_not_in_our_logs_or_the_dashboard(
    client: TestClient, reader: Headers, caplog: pytest.LogCaptureFixture
) -> None:
    run("DELETE FROM requests")
    with caplog.at_level(logging.DEBUG):
        saved = pin(client, reader, text="A very private wish")
        client.patch("/v1/me/profile", headers=reader, json={"name": "Hana Private"})
        client.patch(f"/v1/pins/{saved['id']}", headers=reader, json={"text": "Private again"})

    rows = str(run("SELECT * FROM requests"))
    assert "PATCH /v1/pins/{pin_id}" in rows
    for place in (caplog.text, rows):
        assert "rivate" not in place
