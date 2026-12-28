""" "Felt this too", what is trending, and the popular books that follow what people talk about."""

from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services import blurts, popular_books
from app.services.blurts import Window
from tests.people import GODAN, Person, error, new_person, run

pytestmark = pytest.mark.usefixtures("tables")

PICKED = [book.title for book in popular_books.PICKED]


@pytest.fixture
def client() -> Iterator[TestClient]:
    run("DELETE FROM blurt_names")
    run("DELETE FROM catalogue")
    with TestClient(app) as test_client:
        yield test_client
    run("DELETE FROM blurt_names")
    run("DELETE FROM catalogue")


@pytest.fixture
def people(client: TestClient) -> list[Person]:
    """As many as it takes before anything is trending."""
    return [new_person(client, "") for _ in range(blurts.PEOPLE_TO_TREND)]


def know(number: int, title: str, author: str = "Its Author", cover: bool = True) -> dict[str, Any]:
    """Puts a book in our own list."""
    book = {
        "title": title,
        "author": author,
        "cover_url": f"https://covers.openlibrary.org/b/id/{number}-M.jpg" if cover else None,
        "catalogue_id": f"/works/OL{number}W",
    }
    run(
        "INSERT INTO catalogue (catalogue_id, title, other_titles, author, cover_url, readers,"
        " editions, title_words, words) VALUES (:catalogue_id, :title, '{}', :author, :cover_url,"
        " 9, 1, '{}', '')",
        **book,
    )
    return book


def post(person: Person, text: str = "I cried.", book: dict[str, Any] = GODAN) -> Any:
    response = person.ask("POST", "/blurts", client_id=uuid4().hex, book=book, text=text)
    assert response.status_code == 201, response.text
    return response.json()


def look(person: Person, after: str = "") -> Any:
    return person.ask("GET", f"/blurts?after={after}" if after else "/blurts").json()


def feel(person: Person, blurt: Any, method: str = "POST") -> int:
    return person.ask(method, f"/blurts/{blurt['id']}/felt").status_code


def popular(person: Person) -> list[str]:
    books = person.ask("GET", "/books/popular").json()
    assert len(books) == len(PICKED)
    assert all(book["cover_url"] and book["catalogue_id"] for book in books)
    return [book["title"] for book in books]


# Felt this too


def test_it_counts_once_for_each_person(people: list[Person]) -> None:
    hana, asha, ravi, *_ = people
    blurt = post(hana)
    before = look(ravi)

    assert [feel(asha, blurt), feel(asha, blurt), feel(ravi, blurt)] == [204] * 3

    for person, mine in ((asha, True), (hana, False)):
        [seen] = look(person)["blurts"]
        assert (seen["felt"], seen["felt_by_me"]) == (2, mine)
    # Open apps hear about it
    assert [one["felt"] for one in look(ravi, before["newest"])["blurts"]] == [2]


def test_they_can_take_it_back(people: list[Person]) -> None:
    hana, asha, *_ = people
    blurt = post(hana)
    feel(asha, blurt)

    assert [feel(asha, blurt, "DELETE"), feel(asha, blurt, "DELETE")] == [204] * 2

    [seen] = look(asha)["blurts"]
    assert (seen["felt"], seen["felt_by_me"]) == (0, False)
    assert run("SELECT 1 FROM blurt_felt") == []


def test_sending_it_again_changes_nothing(people: list[Person]) -> None:
    hana, asha, *_ = people
    blurt = post(hana)
    feel(asha, blurt)
    before = look(hana)

    feel(asha, blurt)

    assert look(hana, before["newest"])["blurts"] == []


def test_not_their_own_and_not_one_that_is_gone(people: list[Person]) -> None:
    hana, asha, *_ = people
    blurt = post(hana)

    assert error(hana.ask("POST", f"/blurts/{blurt['id']}/felt")) == (422, "invalid_input")
    hana.ask("DELETE", f"/blurts/{blurt['id']}")
    assert error(asha.ask("POST", f"/blurts/{blurt['id']}/felt")) == (404, "not_found")
    assert error(asha.ask("DELETE", f"/blurts/{blurt['id']}/felt")) == (404, "not_found")


def test_it_goes_when_someone_deletes_everything(people: list[Person]) -> None:
    hana, asha, ravi, *_ = people
    blurt = post(hana)
    feel(asha, blurt)
    feel(ravi, blurt)
    before = look(hana)

    asha.ask("DELETE", "/me")

    [changed] = look(hana, before["newest"])["blurts"]
    assert changed["felt"] == 1


def test_it_stays_after_a_new_start(people: list[Person]) -> None:
    hana, asha, *_ = people
    feel(asha, post(hana))

    app.state.window = Window(app.state.sessions)

    [seen] = look(asha)["blurts"]
    assert (seen["felt"], seen["felt_by_me"]) == (1, True)


# Trending


def test_nothing_is_trending_until_enough_people_are_there(people: list[Person]) -> None:
    book = know(7, "Talked about")
    posted = [post(person, book=book) for person in people[:-1]]
    for person in people[1:5]:
        feel(person, posted[0])
    assert look(people[0])["trending"] is None

    post(people[-1], book=book)

    trending = look(people[0])["trending"]
    assert [one["id"] for one in trending["blurts"]] == [posted[0]["id"]]
    assert trending["books"] == [{"book": book, "people": 10}]


def test_the_most_felt_come_first(people: list[Person]) -> None:
    posted = [post(person, str(number)) for number, person in enumerate(people)]
    for number, felt in ((0, 3), (1, 5), (2, 2), (3, 3)):
        others = [person for person in people if person is not people[number]]
        for person in others[:felt]:
            feel(person, posted[number])

    trending = look(people[4])["trending"]

    # With the same number, the newest one is first
    assert [(one["text"], one["felt"]) for one in trending["blurts"]] == [
        ("1", 5),
        ("3", 3),
        ("0", 3),
    ]
    assert trending["books"] == []


def test_only_a_few_are_trending(people: list[Person], monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(blurts, "MOST_TRENDING", 2)
    monkeypatch.setattr(blurts, "ENOUGH_PEOPLE", 1)
    for number, person in enumerate(people):
        blurt = post(person, book=know(number + 1, f"Book {number}"))
        feel(people[number - 1], blurt)

    trending = look(people[0])["trending"]

    assert (len(trending["blurts"]), len(trending["books"])) == (2, 2)


def test_a_covered_spoiler_is_never_trending(people: list[Person]) -> None:
    # The fake covers this one
    spoiler = post(people[0], "He died at the end.")
    for person in people[1:]:
        post(person)
        feel(person, spoiler)

    assert look(people[1])["trending"] is None


def test_what_someone_hid_is_not_trending_for_them(people: list[Person]) -> None:
    blurt = post(people[0])
    for person in people[1:]:
        post(person)
        feel(person, blurt)

    people[1].ask("POST", f"/blurts/{blurt['id']}/reports", reason="other")
    people[2].ask("POST", f"/blurts/{blurt['id']}/hide-person")

    assert look(people[1])["trending"] is look(people[2])["trending"] is None
    assert len(look(people[3])["trending"]["blurts"]) == 1


# The popular books


def test_what_people_talk_about_comes_first(people: list[Person]) -> None:
    most, some, few = know(7, "Most"), know(8, "Some"), know(9, "Few")
    assert popular(people[0]) == PICKED
    for person in people[:4]:
        post(person, book=most)
    for person in people[:3]:
        post(person, book=some)
    for person in people[:2]:
        post(person, book=few)

    assert popular(people[0]) == ["Most", "Some", *PICKED[:18]]


def test_one_person_cannot_make_a_book_popular(people: list[Person]) -> None:
    book = know(7, "My own book")
    for _ in range(5):
        post(people[0], book=book)

    assert popular(people[1]) == PICKED


def test_only_books_of_our_own_list_with_a_cover(people: list[Person]) -> None:
    bare = know(7, "Without a cover", cover=False)
    for person in people:
        post(person, book={"title": "Typed by hand"})
        post(person, book=bare)

    assert popular(people[0]) == PICKED
    # Both can be talked about, but a typed title never gets above everyone else's
    assert [one["book"]["title"] for one in look(people[0])["trending"]["books"]] == [
        "Without a cover"
    ]


def test_a_book_is_there_only_once(people: list[Person]) -> None:
    """The catalogue has some books more than once."""
    copies = [know(7, "Godan", "Premchand"), know(8, "The Godan", "Munshi Premchand")]
    for number, person in enumerate(people[:4]):
        post(person, book=copies[number % 2])

    found = popular(people[0])

    assert found[0] in {"Godan", "The Godan"}
    assert sum("Godan" in title for title in found) == 1


def test_a_book_leaves_when_people_stop_talking_about_it(people: list[Person]) -> None:
    book = know(7, "For a while")
    posted = [post(person, book=book) for person in people[:3]]
    assert popular(people[0])[0] == "For a while"

    people[0].ask("DELETE", f"/blurts/{posted[0]['id']}")

    assert popular(people[0]) == PICKED


def test_while_it_is_switched_off_only_ours_are_there(people: list[Person]) -> None:
    book = know(7, "Talked about")
    for person in people:
        post(person, book=book)
    app.state.blurts_open = False

    assert popular(people[0]) == PICKED
    assert error(people[0].ask("POST", f"/blurts/{uuid4()}/felt")) == (404, "not_found")
