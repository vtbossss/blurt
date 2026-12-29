"""How far someone is at least, from what happened in the story. Only ever a suggestion."""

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
from app.services import story
from scripts import story_samples
from tests.people import Person, new_person, run

pytestmark = pytest.mark.usefixtures("tables")

# The fake knows an event only in exactly our words
COW = "Hori dreams of having a cow."
POISON = "His brother Heera poisons the cow and runs away. I was so angry."
COW_AT, POISON_AT = 3, 24


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def hana(client: TestClient) -> Person:
    app.state.sarvam = create_fake_sarvam()
    return new_person(client, "Hana")


def add(hana: Person, title: str = "Godan", author: str = "Premchand") -> str:
    book: str = hana.ask("POST", "/books", title=title, author=author).json()["id"]
    return book


def tell(hana: Person, book: str, words: str) -> Any:
    response = hana.client.post(
        f"/v1/books/{book}/entries",
        headers=hana.headers,
        data={"text": words, "client_id": str(uuid4())},
    )
    assert response.status_code == 201, response.text
    return response.json()


def bar(hana: Person) -> tuple[int | None, int | None]:
    """How far they are, and what we suggest."""
    [book] = hana.ask("GET", "/books").json()
    return book["percent"], book["at_least"]


def answer(hana: Person, entry: Any, **body: object) -> Any:
    response = hana.client.patch(f"/v1/entries/{entry['id']}", headers=hana.headers, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_the_story_only_suggests(hana: Person) -> None:
    entry = tell(hana, add(hana), POISON)

    assert (entry["at_least"], entry["percent"]) == (POISON_AT, None)
    assert bar(hana) == (None, POISON_AT)


def test_a_yes_moves_the_bar(hana: Person) -> None:
    entry = tell(hana, add(hana), POISON)

    changed = answer(hana, entry, percent=entry["at_least"])

    assert (changed["percent"], changed["at_least"]) == (POISON_AT, None)
    assert bar(hana) == (POISON_AT, None)


def test_a_no_takes_it_away(hana: Person) -> None:
    entry = tell(hana, add(hana), POISON)

    assert answer(hana, entry, at_least=None)["at_least"] is None
    assert bar(hana) == (None, None)


def test_their_page_is_an_answer_too(hana: Person) -> None:
    book = add(hana)
    hana.ask("PATCH", f"/books/{book}", pages=200)
    entry = tell(hana, book, POISON)

    assert answer(hana, entry, page=30)["at_least"] is None
    assert bar(hana) == (15, None)


def test_nobody_can_send_a_suggestion(hana: Person) -> None:
    entry = tell(hana, add(hana), POISON)

    answered = hana.ask("PATCH", f"/entries/{entry['id']}", at_least=90)

    assert answered.json()["error"]["code"] == "invalid_input"


def test_what_they_say_themselves_comes_first(hana: Person) -> None:
    book = add(hana)

    entry = tell(hana, book, f"I'm halfway. {POISON}")

    assert (entry["percent"], entry["at_least"]) == (50, None)
    # An early part again does not suggest to go back
    assert tell(hana, book, COW)["at_least"] is None
    assert bar(hana) == (50, None)


def test_the_furthest_one_counts_until_they_say_more(hana: Person) -> None:
    book = add(hana)
    tell(hana, book, POISON)
    tell(hana, book, COW)
    assert bar(hana) == (None, POISON_AT)

    hana.ask("PATCH", f"/books/{book}", pages=200)
    # They started again, so what we found before is old
    tell(hana, book, "I'm on page 2 again.")
    assert bar(hana) == (1, None)
    tell(hana, book, COW)
    assert bar(hana) == (1, COW_AT)


def test_a_suggestion_keeps_the_recap(hana: Person) -> None:
    book = add(hana)
    entry = tell(hana, book, POISON)
    first = hana.ask("POST", f"/books/{book}/recaps", scope="recent")

    answer(hana, entry, percent=entry["at_least"])

    again = hana.ask("POST", f"/books/{book}/recaps", scope="recent")
    assert (first.status_code, again.status_code) == (201, 200)


def test_a_book_without_a_map_gets_no_suggestion(hana: Person) -> None:
    book = add(hana, "My Neighbour's Cow", "Nobody Known")

    assert tell(hana, book, POISON)["at_least"] is None


@pytest.mark.parametrize(
    ("title", "author", "known"),
    [
        ("Godan", "Premchand", True),
        ("Godaan", "Munshi Premchand", True),
        ("गोदान", "प्रेमचंद", True),
        ("godan", "", True),
        ("The Alchemist", "Paulo Coelho", True),
        # Another book with the same name
        ("The Alchemist", "Ben Jonson", False),
        ("Godan and other stories", "Premchand", False),
    ],
)
def test_a_map_is_only_for_its_own_book(title: str, author: str, known: bool) -> None:
    assert (story.find_map(title, author) is not None) is known


def test_every_map_makes_sense() -> None:
    assert len({id(book) for book in story.MAPS.values()}) > 0
    for title, book in story.MAPS.items():
        percents = [one.percent for one in book.events]
        assert percents == sorted(set(percents)), title
        assert 0 < percents[0] <= percents[-1] < 100, title
        assert len(book.events) >= 5, title
        assert all(one.what and '"' not in one.what for one in book.events), title


def test_every_sample_is_about_an_event_that_we_know() -> None:
    for title, words, right in story_samples.SAID:
        book = story.find_map(title, "")
        assert book, title
        assert right is None or right in [one.percent for one in book.events], words


def find(event: object, sure: list[float] | None = None) -> tuple[int | None, int]:
    """The suggestion for Godan if Sarvam answers this, and how often we asked."""
    asked = 0
    book = story.find_map("Godan", "")
    assert book

    def handler(request: httpx2.Request) -> httpx2.Response:
        nonlocal asked
        asked += 1
        if isinstance(event, httpx2.Response):
            return event
        if request.url.path == "/v2/systemone":
            scores = (sure or []) + [0.0] * len(book.events)
            answers = {
                str(n): {"score": 1.0, "noul": score}
                for n, score in enumerate(scores[: len(book.events)])
            }
            return httpx2.Response(
                200, json={"answers": answers, "usage": {"input_tokens": 9, "output_tokens": 0}}
            )
        choice = {"finish_reason": "stop", "message": {"content": json.dumps({"event": event})}}
        usage = {"prompt_tokens": 300, "completion_tokens": 5}
        return httpx2.Response(200, json={"choices": [choice], "usage": usage})

    async def ask() -> int | None:
        client = Sarvam("key", transport=httpx2.MockTransport(handler))
        try:
            event = await story.find(client, "Godan", "", "The cow is dead.")
            return event.percent if event else None
        finally:
            await client.close()

    return asyncio.run(ask()), asked


def test_the_second_one_says_which_event_it_is() -> None:
    # Off by one is what Sarvam 105B often does
    assert find(2, [0.1, 0.2, 0.9]) == (POISON_AT, 2)


def test_we_only_ask_which_if_there_is_one() -> None:
    assert find(None) == (None, 1)


@pytest.mark.parametrize("event", [0, 99, "two"])
def test_an_odd_answer_is_no_event(event: object) -> None:
    assert find(event) == (None, 1)


def test_we_say_nothing_if_we_are_not_sure() -> None:
    assert find(3, [0.1, 0.2, 0.49]) == (None, 2)


def test_a_problem_never_loses_the_entry(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)

    assert find(httpx2.Response(500, json={"error": {"code": "internal_server_error"}}))[0] is None


def people(client: TestClient, *pages: int, words: str = POISON) -> list[Person]:
    """Each of them tells the event, and types their page. The book has 200 pages."""
    found = []
    for number, page in enumerate(pages):
        one = new_person(client, f"Reader {number}")
        book = add(one)
        one.ask("PATCH", f"/books/{book}", pages=200)
        answer(one, tell(one, book, words), page=page)
        found.append(one)
    return found


@pytest.fixture
def nobody_told_it() -> None:
    run("UPDATE entries SET event = NULL")


@pytest.mark.usefixtures("nobody_told_it")
def test_we_learn_the_place_from_several_people(client: TestClient, hana: Person) -> None:
    book = add(hana)
    people(client, 38, 44)
    # Two are not enough, so it is still our own guess
    assert tell(hana, book, POISON)["at_least"] == POISON_AT

    people(client, 120)

    # They were at 19, 22 and 60 percent
    assert tell(hana, book, POISON)["at_least"] == 22
    # Another event of the same book is as before
    assert tell(new := new_person(client, "Mira"), add(new), COW)["at_least"] == COW_AT


@pytest.mark.usefixtures("nobody_told_it")
def test_one_person_counts_once(client: TestClient, hana: Person) -> None:
    [one] = people(client, 38)
    book = one.ask("GET", "/books").json()[0]["id"]
    for page in (40, 42, 44):
        answer(one, tell(one, book, POISON), page=page)

    assert tell(hana, add(hana), POISON)["at_least"] == POISON_AT


@pytest.mark.usefixtures("nobody_told_it")
def test_a_yes_to_our_own_number_teaches_nothing(client: TestClient, hana: Person) -> None:
    for number in range(4):
        one = new_person(client, f"Reader {number}")
        entry = tell(one, add(one), POISON)
        answer(one, entry, percent=entry["at_least"])

    assert run("SELECT count(*) FROM entries WHERE event IS NOT NULL")[0][0] == 0
    # A percent of their own does
    entry = tell(hana, add(hana), POISON)
    answer(hana, entry, percent=30)
    assert run("SELECT count(*) FROM entries WHERE event IS NOT NULL")[0][0] == 1


@pytest.mark.usefixtures("nobody_told_it")
def test_after_a_no_it_does_not_count(hana: Person) -> None:
    entry = tell(hana, add(hana), POISON)

    answer(hana, entry, at_least=None)

    assert run("SELECT count(*) FROM entries WHERE event IS NOT NULL")[0][0] == 0


@pytest.mark.usefixtures("nobody_told_it")
def test_it_forgets_people_who_delete_their_data(client: TestClient, hana: Person) -> None:
    told = people(client, 38, 44, 120)
    assert tell(hana, add(hana), POISON)["at_least"] == 22

    told[0].ask("DELETE", "/me")

    other = new_person(client, "Mira")
    assert tell(other, add(other), POISON)["at_least"] == POISON_AT


@pytest.mark.usefixtures("nobody_told_it")
def test_we_keep_only_our_own_words(hana: Person) -> None:
    entry = tell(hana, add(hana), POISON)

    [saved] = run("SELECT event FROM entries WHERE id = :id", id=entry["id"])
    assert saved.event == "godan: His brother Heera poisons the cow and runs away"
    # The app never gets it
    assert "event" not in entry


@pytest.mark.parametrize(
    ("places", "learned"),
    [
        ([], POISON_AT),
        ([10, 11], POISON_AT),
        ([20, 21, 60], 21),
        # One mistake does not pull it down
        ([1, 21, 22, 23, 90], 21),
        ([1, 2, *range(20, 58)], 22),
    ],
)
def test_the_lowest_ones_say_where_it_is(places: list[int], learned: int) -> None:
    book = story.find_map("Godan", "")
    assert book
    event = next(one for one in book.events if one.percent == POISON_AT)

    assert story.learned(event, places) == learned
