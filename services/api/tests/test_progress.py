"""How far someone is in a book: their page, and how many pages it has."""

import asyncio
import json
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.main import app
from app.services import progress
from app.services.progress import NOTHING, HowFar
from scripts import progress_samples
from tests.people import run

pytestmark = pytest.mark.usefixtures("tables")

HABITS = {
    "title": "Atomic Habits",
    "author": "James Clear",
    "cover_url": None,
    "catalogue_id": "/works/OL17930368W",
}


@pytest.fixture
def client() -> Iterator[TestClient]:
    run("DELETE FROM catalogue")
    with TestClient(app) as test_client:
        test_client.headers.update(new_reader(test_client))
        yield test_client
    run("DELETE FROM catalogue")


def new_reader(client: TestClient) -> dict[str, str]:
    return {"Authorization": f"Bearer {client.post('/v1/readers').json()['token']}"}


def know(pages: int | None) -> None:
    """Our own list has this book."""
    run(
        "INSERT INTO catalogue (catalogue_id, title, other_titles, author, readers, editions,"
        " pages, title_words, words) VALUES (:id, 'x', '{}', 'x', 0, 1, :pages, '{}', '')",
        id=HABITS["catalogue_id"],
        pages=pages,
    )


@pytest.fixture
def book(client: TestClient) -> str:
    book_id: str = client.post("/v1/books", json=HABITS).json()["id"]
    return book_id


def say(book: str, hours_ago: float = 0) -> str:
    """Save an entry straight away, without Sarvam."""
    entry = str(uuid4())
    run(
        "INSERT INTO entries (id, book_id, client_id, chapter, language, transcript,"
        " transcript_shown, takeaways, mood, created_at) VALUES (:id, :book, :client, '', 'en-IN',"
        " 'words', 'words', CAST(:takeaways AS jsonb), 'calm',"
        " clock_timestamp() - :ago * interval '1 hour')",
        id=entry,
        client=entry,
        book=book,
        takeaways=json.dumps(["It was slow."]),
        ago=hours_ago,
    )
    return entry


def stop_at(client: TestClient, entry: str, page: int | None) -> Any:
    response = client.patch(f"/v1/entries/{entry}", json={"page": page})
    assert response.status_code == 200, response.text
    return response.json()


def bar(client: TestClient) -> tuple[int | None, int | None]:
    [book] = client.get("/v1/books").json()
    return book["page"], book["pages"]


def percent(client: TestClient) -> int | None:
    [book] = client.get("/v1/books").json()
    share: int | None = book["percent"]
    return share


def tell(client: TestClient, book: str, words: str) -> Any:
    """Type an entry. The free fake understands a few of these words."""
    app.state.sarvam = create_fake_sarvam()
    data = {"text": words, "client_id": str(uuid4())}
    response = client.post(f"/v1/books/{book}/entries", data=data)
    assert response.status_code == 201, response.text
    return response.json()


def test_the_bar_is_their_page_out_of_all_pages(client: TestClient, book: str) -> None:
    know(322)
    entry = say(book)
    assert bar(client) == (None, 322)

    assert stop_at(client, entry, 120)["page"] == 120

    assert bar(client) == (120, 322)
    assert client.get(f"/v1/books/{book}/entries").json()[0]["page"] == 120


def test_the_newest_page_counts(client: TestClient, book: str) -> None:
    know(322)
    first, second = say(book, hours_ago=5), say(book, hours_ago=2)
    say(book)
    stop_at(client, second, 80)
    # Someone can fill in an older one later, or read a book again
    stop_at(client, first, 200)

    assert bar(client) == (80, 322)
    client.delete(f"/v1/entries/{second}")
    assert bar(client) == (200, 322)
    stop_at(client, first, None)
    assert bar(client) == (None, 322)


def test_their_own_copy_can_have_another_number(client: TestClient, book: str) -> None:
    know(322)
    address = f"/v1/books/{book}"

    assert client.patch(address, json={"pages": 288}).json()["pages"] == 288
    # Nothing else changes it
    assert client.patch(address, json={"hidden_from_friends": True}).json()["pages"] == 288
    stop_at(client, say(book), 300)
    assert bar(client) == (300, 288)

    assert client.patch(address, json={"pages": None}).json()["pages"] == 322
    assert client.get("/v1/books").json()[0]["hidden_from_friends"] is True


def test_only_the_reader_gets_their_own_number(client: TestClient, book: str) -> None:
    know(322)
    client.patch(f"/v1/books/{book}", json={"pages": 288})

    client.headers.update(new_reader(client))
    client.post("/v1/books", json=HABITS)

    assert bar(client) == (None, 322)


def test_past_our_last_page_our_number_was_wrong(client: TestClient, book: str) -> None:
    know(322)
    entry = say(book)

    stop_at(client, entry, 322)
    assert bar(client) == (322, 322)
    stop_at(client, entry, 340)
    # So the app asks how many their copy has
    assert bar(client) == (340, None)
    client.patch(f"/v1/books/{book}", json={"pages": 448})
    assert bar(client) == (340, 448)


@pytest.mark.parametrize("listed", [True, False])
def test_without_a_number_there_is_no_bar(client: TestClient, book: str, listed: bool) -> None:
    if listed:
        know(None)

    stop_at(client, say(book), 120)

    assert bar(client) == (120, None)


def test_a_book_added_by_hand_can_have_a_bar(client: TestClient) -> None:
    know(322)
    mine = client.post("/v1/books", json={"title": "Dadi's old book"}).json()
    assert (mine["page"], mine["pages"]) == (None, None)

    client.patch(f"/v1/books/{mine['id']}", json={"pages": 90})
    stop_at(client, say(mine["id"]), 45)

    assert bar(client) == (45, 90)


@pytest.mark.parametrize("wrong", [0, -5, 20_001, 1.5, "ten"])
def test_a_page_must_make_sense(client: TestClient, book: str, wrong: object) -> None:
    entry = say(book)

    for answer in (
        client.patch(f"/v1/entries/{entry}", json={"page": wrong}),
        client.patch(f"/v1/books/{book}", json={"pages": wrong}),
    ):
        assert answer.status_code == 422
        assert answer.json()["error"]["code"] == "invalid_input"
    assert bar(client) == (None, None)


def test_nobody_else_can_change_it(client: TestClient, book: str) -> None:
    entry = say(book)
    stranger = new_reader(client)

    for answer in (
        client.patch(f"/v1/entries/{entry}", headers=stranger, json={"page": 9}),
        client.patch(f"/v1/books/{book}", headers=stranger, json={"pages": 9}),
    ):
        assert answer.status_code == 404
    assert bar(client) == (None, None)


def recaps() -> int:
    return len(run("SELECT id FROM recaps"))


def test_a_page_does_not_cost_a_new_recap(client: TestClient, book: str) -> None:
    run("DELETE FROM recaps")
    entry = say(book)
    first = client.post(f"/v1/books/{book}/recaps", json={"scope": "recent"})
    assert first.status_code == 201

    stop_at(client, entry, 120)

    again = client.post(f"/v1/books/{book}/recaps", json={"scope": "recent"})
    assert (again.status_code, again.json()) == (200, first.json())
    # The recap can say the chapter, so that one makes a new one
    client.patch(f"/v1/entries/{entry}", json={"chapter": "4", "page": 130})
    assert recaps() == 0


def test_only_new_takeaways_count_as_a_correction(client: TestClient, book: str) -> None:
    """After a correction, their full words stay out of the recap, and it gets less good."""
    entry = say(book)
    edited = "SELECT edited_at FROM entries WHERE id = :id"

    client.patch(f"/v1/entries/{entry}", json={"chapter": "4", "page": 130})
    assert run(edited, id=entry)[0].edited_at is None
    client.patch(f"/v1/entries/{entry}", json={"takeaways": ["It was calm."]})
    assert run(edited, id=entry)[0].edited_at


def test_friends_do_not_see_it() -> None:
    shapes = app.openapi()["components"]["schemas"]

    assert "page" in shapes["BookResponse"]["properties"]
    for name in ("SharedBook", "FriendResponse", "CircleResponse"):
        assert not {"page", "pages"} & shapes[name]["properties"].keys()


def test_saying_the_page_moves_the_bar(client: TestClient, book: str) -> None:
    know(322)

    entry = tell(client, book, "I'm on page 161. He told her the truth.")

    assert (entry["page"], entry["percent"]) == (161, None)
    assert (bar(client), percent(client)) == ((161, 322), 50)
    # Saying nothing about it later does not take it away
    tell(client, book, "She left.")
    assert percent(client) == 50


def test_halfway_needs_no_number_of_pages(client: TestClient, book: str) -> None:
    entry = tell(client, book, "I'm halfway, and I still don't trust him.")

    assert (entry["page"], entry["percent"]) == (None, 50)
    assert (bar(client), percent(client)) == ((None, None), 50)
    tell(client, book, "I finished the book!")
    assert percent(client) == 100


def test_they_can_say_how_many_pages_their_copy_has(client: TestClient, book: str) -> None:
    know(322)

    tell(client, book, "I'm on page 45 of 210.")

    assert (bar(client), percent(client)) == ((45, 210), 21)


def test_the_newest_of_a_page_and_a_share_counts(client: TestClient, book: str) -> None:
    know(200)
    tell(client, book, "I'm on page 20.")
    entry = tell(client, book, "I'm halfway now.")
    # Page 20 is old, so it goes with it
    assert (bar(client), percent(client)) == ((None, 200), 50)

    # They can correct what we heard
    changed = stop_at(client, entry["id"], 120)
    assert (changed["page"], changed["percent"]) == (120, None)
    assert percent(client) == 60
    done = client.patch(f"/v1/entries/{entry['id']}", json={"percent": 100}).json()
    assert (done["page"], done["percent"]) == (None, 100)
    client.patch(f"/v1/entries/{entry['id']}", json={"percent": None})
    assert (bar(client), percent(client)) == ((20, 200), 10)


def test_the_bar_never_goes_over_the_end(client: TestClient, book: str) -> None:
    client.patch(f"/v1/books/{book}", json={"pages": 300})
    entry = say(book)

    stop_at(client, entry, 310)
    assert percent(client) == 100
    # The first page is a start
    stop_at(client, entry, 1)
    assert percent(client) == 1


@pytest.mark.parametrize("wrong", [0, 101, "half"])
def test_a_share_must_make_sense(client: TestClient, book: str, wrong: object) -> None:
    answer = client.patch(f"/v1/entries/{say(book)}", json={"percent": wrong})

    assert answer.json()["error"]["code"] == "invalid_input"


def find(words: str, answer: object) -> tuple[HowFar, int]:
    """What we hear if Sarvam answers this, and how often we asked."""
    asked = 0

    def handler(_: httpx2.Request) -> httpx2.Response:
        nonlocal asked
        asked += 1
        if isinstance(answer, httpx2.Response):
            return answer
        choice = {"finish_reason": "stop", "message": {"content": json.dumps(answer)}}
        usage = {"prompt_tokens": 300, "completion_tokens": 15}
        return httpx2.Response(200, json={"choices": [choice], "usage": usage})

    async def ask() -> HowFar:
        client = Sarvam("key", transport=httpx2.MockTransport(handler))
        try:
            return await progress.find(client, words)
        finally:
            await client.close()

    return asyncio.run(ask()), asked


@pytest.mark.parametrize(
    "words", ["He lied to her.", "वो चुप हो गई।", "அவன் பொய் சொன்னான்.", "She has four children."]
)
def test_most_entries_cost_nothing_more(words: str) -> None:
    assert find(words, {"page": 4, "pages": None, "percent": None}) == (NOTHING, 0)


def test_every_language_can_say_it() -> None:
    for language, said in progress_samples.SAID.items():
        for words, right in said[:3]:
            assert progress.SAYS_HOW_FAR.search(words), (language, words, right)


@pytest.mark.parametrize(
    ("answer", "right"),
    [
        ({"page": 45, "pages": 210, "percent": None}, HowFar(45, 210)),
        ({"page": None, "pages": None, "percent": 50}, HowFar(percent=50)),
        ({"page": 0, "pages": -1, "percent": 0}, NOTHING),
        ({"page": 99_999, "pages": None, "percent": 140}, NOTHING),
        # One of them is wrong, and we cannot know which
        ({"page": 300, "pages": 210, "percent": None}, NOTHING),
        ({"page": "ten"}, NOTHING),
        (httpx2.Response(500, json={"error": {"code": "internal_server_error"}}), NOTHING),
    ],
)
def test_only_numbers_that_make_sense_are_kept(
    monkeypatch: pytest.MonkeyPatch, answer: object, right: HowFar
) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)

    assert find("I'm on page ten.", answer)[0] == right
