"""Circles: a few people, one book, and only the thoughts that someone chose to share."""

import json
import logging
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.main import app
from app.services import circles
from app.services.limits import SpoilerChecks
from tests.people import GODAN, People, Person, error, make_friends, new_person, run

pytestmark = pytest.mark.usefixtures("tables")

BOOK = GODAN | {"cover_url": None}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def person(client: TestClient) -> People:
    return partial(new_person, client)


def friends_of(hana: Person, person: People, *names: str) -> list[Person]:
    people = [person(name) for name in names]
    for one in people:
        make_friends(hana, one)
    return people


def start(hana: Person, *others: Person, status: int = 201, **body: object) -> Any:
    ids = [one.id for one in others]
    named = {"name": "Slow readers"} if len(others) > 1 else {}
    response = hana.ask("POST", "/circles", **{"book": GODAN, "member_ids": ids} | named | body)
    assert response.status_code == status, response.text
    return response.json()


def share(one: Person, circle: Any, *texts: str, status: int = 200, **body: object) -> Any:
    """Each text is a new entry about the book."""
    thoughts = []
    for words in texts:
        entry = one.read(words=words)
        thoughts.append({"entry_id": entry["id"], "text": entry["takeaways"][0]})
    response = one.ask("POST", f"/circles/{circle['id']}/thoughts", thoughts=thoughts, **body)
    assert response.status_code == status, response.text
    return response.json()


def seen_by(one: Person) -> list[Any]:
    response = one.ask("GET", "/circles")
    assert response.status_code == 200
    found: list[Any] = response.json()
    return found


def texts(circle: Any) -> list[str]:
    return [thought["text"] for thought in circle["thoughts"]]


def names(circle: Any) -> list[str]:
    return [member["name"] for member in circle["members"]]


def test_two_friends_read_one_book(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")

    circle = start(hana, asha)

    assert circle == {
        "id": circle["id"],
        "name": None,
        "started_by_me": True,
        "book": BOOK,
        "members": [{"id": asha.id, "name": "Asha"}],
        "seen_at": circle["seen_at"],
        "thoughts": [],
    }
    assert seen_by(hana) == [circle]
    [hers] = seen_by(asha)
    assert hers == circle | {
        "started_by_me": False,
        "members": [{"id": hana.id, "name": "Hana"}],
    }
    # It is on nobody's shelf
    assert asha.ask("GET", "/books").json() == hana.ask("GET", "/books").json() == []


def test_each_member_gets_only_what_was_shared(person: People) -> None:
    """The whole answer. If something new shows up here, think about whether others may see it."""
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    asha.ask("PATCH", "/me/profile", line="A secret line")
    circle = start(hana, asha)
    asha.read(words="A secret thought that stays in the journal.")
    entry = asha.read(words="The cow is his whole dream. This secret stays too.")

    mine = asha.ask(
        "POST",
        f"/circles/{circle['id']}/thoughts",
        thoughts=[{"entry_id": entry["id"], "text": "The cow is his whole dream."}],
    ).json()

    [thought] = mine["thoughts"]
    assert thought == {
        "id": thought["id"],
        "author_id": None,
        "author_name": None,
        "text": "The cow is his whole dream.",
        "hidden": False,
        "entry_id": entry["id"],
        "created_at": thought["created_at"],
    }
    [seen] = seen_by(hana)
    assert seen["thoughts"] == [
        thought | {"author_id": asha.id, "author_name": "Asha", "entry_id": None}
    ]
    for private in ("ecret", entry["id"], entry["book_id"]):
        assert private not in str(seen)


def test_someone_outside_finds_nothing(person: People) -> None:
    """Also with the right IDs, and also a friend of everyone in it."""
    hana = person("Hana")
    asha, eve = friends_of(hana, person, "Asha", "Eve")
    circle = start(hana, asha)
    thought = share(hana, circle, "He lied.")["thoughts"][0]
    entry = eve.read()
    base = f"/circles/{circle['id']}"

    for response in (
        eve.ask("PATCH", base, name="Mine"),
        eve.ask("DELETE", f"{base}/members/me"),
        eve.ask("DELETE", f"{base}/members/{asha.id}"),
        eve.ask("POST", f"{base}/seen"),
        eve.ask(
            "POST",
            f"{base}/thoughts",
            thoughts=[{"entry_id": entry["id"], "text": entry["takeaways"][0]}],
        ),
        eve.ask("PATCH", f"{base}/thoughts/{thought['id']}", hidden=True),
        eve.ask("DELETE", f"{base}/thoughts/{thought['id']}"),
        eve.ask("POST", "/invites", circle_id=circle["id"]),
        hana.ask("POST", f"/circles/{uuid4()}/seen"),
    ):
        assert error(response) == (404, "not_found")
    assert seen_by(eve) == []
    assert names(seen_by(hana)[0]) == ["Asha"]
    assert len(seen_by(hana)[0]["thoughts"]) == 1


def test_only_friends_can_be_added(person: People) -> None:
    hana, stranger = person("Hana"), person("Eve")
    [asha] = friends_of(hana, person, "Asha")

    for others in ([stranger], [asha, stranger], [hana]):
        assert start(hana, *others, status=404)["error"]["code"] == "not_found"
    assert seen_by(hana) == seen_by(asha) == seen_by(stranger) == []


@pytest.mark.parametrize(
    "body",
    [
        {"member_ids": []},
        {"member_ids": [str(uuid4()) for _ in range(5)]},
        {"member_ids": ["me"]},
        {"book": {"author": "Premchand"}},
        {"book": GODAN | {"cover_url": "https://elsewhere.example/1.jpg"}},
        {"name": "x" * 41},
        {"name": " "},
    ],
)
def test_a_wrong_circle_is_refused(person: People, body: dict[str, Any]) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")

    assert start(hana, asha, status=422, **body)["error"]["code"] == "invalid_input"


def test_more_than_two_people_need_a_name(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")

    refused = start(hana, asha, ravi, status=422, name=None)
    circle = start(hana, asha, ravi, name="  धीरे पढ़ने वाले ")

    assert "name" in refused["error"]["message"]
    assert circle["name"] == "धीरे पढ़ने वाले"
    assert names(circle) == ["Asha", "Ravi"]
    assert names(seen_by(ravi)[0]) == ["Hana", "Asha"]
    # Two people are "You and Asha"
    assert start(hana, asha, name="Ignored")["name"] is None


def test_the_same_people_with_the_same_book_have_one_circle(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    circle = start(hana, asha)

    # From either side, twice in the list, and typed by hand
    by_hand = {"title": "GODAN", "author": "premchand"}
    assert start(asha, hana, status=200)["id"] == circle["id"]
    assert start(hana, asha, asha, status=200)["id"] == circle["id"]
    assert start(hana, asha, status=200, book=by_hand)["id"] == circle["id"]
    others = [
        start(hana, asha, ravi),
        start(hana, ravi),
        start(hana, asha, book=GODAN | {"catalogue_id": "/works/OL1W"}),
        start(hana, asha, book={"title": "Another", "author": "Premchand"}),
    ]
    assert len({one["id"] for one in [circle, *others]}) == 5


def test_only_so_many_circles(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(circles, "MOST_CIRCLES", 1)
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    start(hana, asha)

    # The other one can be the one with too many
    for one, other in ((hana, ravi), (ravi, hana)):
        assert start(one, other, status=422)["error"]["code"] == "invalid_input"
    assert seen_by(ravi) == []


def test_a_circle_with_a_name_can_be_renamed_by_anyone_in_it(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    circle, pair = start(hana, asha, ravi), start(hana, asha)

    renamed = ravi.ask("PATCH", f"/circles/{circle['id']}", name=" Fast \n readers ")

    assert renamed.json()["name"] == "Fast readers"
    assert {one["name"] for one in seen_by(asha)} == {"Fast readers", None}
    refused = asha.ask("PATCH", f"/circles/{pair['id']}", name="Us")
    assert error(refused) == (422, "invalid_input")


def test_thoughts_come_newest_first_and_the_first_picked_on_top(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)

    share(hana, circle, "One.", "Two.")
    after = share(asha, circle, "Three.")

    assert texts(after) == ["Three.", "One.", "Two."]
    assert [thought["author_name"] for thought in after["thoughts"]] == [None, "Hana", "Hana"]


def test_only_the_newest_thoughts_are_sent(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(circles, "MOST_THOUGHTS", 2)
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle, other = start(hana, asha), start(hana, asha, book={"title": "B", "author": "C"})
    share(hana, circle, "One.", "Two.", "Three.")

    assert {one["id"]: texts(one) for one in seen_by(asha)} == {
        circle["id"]: ["One.", "Two."],
        other["id"]: [],
    }


def test_the_circle_with_the_newest_thought_comes_first(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    first, second = start(hana, asha), start(hana, ravi)
    assert [one["id"] for one in seen_by(hana)] == [second["id"], first["id"]]

    share(asha, first, "New!")

    assert [one["id"] for one in seen_by(hana)] == [first["id"], second["id"]]


def test_only_what_is_in_their_journal_about_this_book_can_be_shared(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    mine, theirs = hana.read(words="He lied."), asha.read(words="She knew.")
    another = hana.read({"title": "Another", "author": "Someone"}, "He left.")
    path = f"/circles/{circle['id']}/thoughts"

    def refused(entry: Any, text: str) -> tuple[int, str]:
        good = {"entry_id": mine["id"], "text": "He lied."}
        return error(
            hana.ask("POST", path, thoughts=[good, {"entry_id": entry["id"], "text": text}])
        )

    assert refused(theirs, "She knew.") == (404, "not_found")
    assert refused({"id": str(uuid4())}, "He lied.") == (404, "not_found")
    assert refused(another, "He left.") == (422, "invalid_input")
    for words in ("Buy my book!", "he lied.", "He lied. Buy my book!", "He  lied.", " ", ""):
        assert refused(mine, words) == (422, "invalid_input")
    # All of them or none
    assert seen_by(hana)[0]["thoughts"] == []


@pytest.mark.parametrize(
    "part",
    [
        "उसने झूठ बोला।",
        "Why?\n\nI think he was scared.",
        "he was scared",
        "उसने झूठ बोला। Why?\n\nI think he was scared.",
    ],
)
def test_any_part_of_their_own_words_can_be_shared(person: People, part: str) -> None:
    """Exactly as they wrote it. Nobody wants to share as their own what an AI wrote."""
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    entry = hana.read(words="उसने झूठ बोला। Why?\n\nI think he was scared.")
    path = f"/circles/{circle['id']}/thoughts"

    shared = hana.ask("POST", path, thoughts=[{"entry_id": entry["id"], "text": part}])

    assert texts(shared.json()) == texts(seen_by(asha)[0]) == [part]


def test_their_own_words_stay_shareable_after_correcting_the_takeaways(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    entry = hana.read(words="He lied. She knew.")
    hana.ask("PATCH", f"/entries/{entry['id']}", takeaways=["She was not fooled."])
    path = f"/circles/{circle['id']}/thoughts"

    for text in ("She was not fooled.", "She knew."):
        answer = hana.ask("POST", path, thoughts=[{"entry_id": entry["id"], "text": text}])
        assert answer.status_code == 200


def test_the_same_book_can_be_added_by_hand(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    path = f"/circles/{circle['id']}/thoughts"

    # Some people do not know who wrote it
    for one, author in ((asha, "PREMCHAND"), (hana, "")):
        entry = one.read({"title": "godan ", "author": author}, "He lied.")
        shared = one.ask("POST", path, thoughts=[{"entry_id": entry["id"], "text": "He lied."}])
        assert shared.status_code == 200


def test_without_takeaways_their_words_can_be_shared(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    app.state.sarvam = create_fake_sarvam("no_takeaways")
    entry = hana.read(words="He lied.\nWhy?")
    assert entry["takeaways"] == []

    shared = hana.ask(
        "POST",
        f"/circles/{circle['id']}/thoughts",
        thoughts=[{"entry_id": entry["id"], "text": "He lied.\nWhy?"}],
    )

    assert texts(shared.json()) == ["He lied.\nWhy?"]


def test_shared_twice_it_is_there_once(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    entry = hana.read(words="He lied.")
    body = {"thoughts": [{"entry_id": entry["id"], "text": "He lied."}] * 2}
    path = f"/circles/{circle['id']}/thoughts"

    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(lambda _: hana.ask("POST", path, **body), range(6)))

    assert {answer.status_code for answer in answers} == {200}
    assert len(seen_by(asha)[0]["thoughts"]) == 1
    # Corrected since, and the first answer was lost
    hana.ask("PATCH", f"/entries/{entry['id']}", takeaways=["He did not lie."])
    again = hana.ask("POST", path, **body)
    assert texts(again.json()) == ["He lied."]


def test_a_thought_is_a_copy_until_its_entry_is_deleted(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    entry = hana.read(words="He lied.")
    for circle in (start(hana, asha), start(hana, ravi)):
        thoughts = [{"entry_id": entry["id"], "text": "He lied."}]
        hana.ask("POST", f"/circles/{circle['id']}/thoughts", thoughts=thoughts)

    hana.ask("PATCH", f"/entries/{entry['id']}", takeaways=["Something else."])
    assert [texts(one) for one in seen_by(asha) + seen_by(ravi)] == [["He lied."]] * 2

    hana.ask("DELETE", f"/entries/{entry['id']}")
    assert [texts(one) for one in seen_by(asha) + seen_by(ravi)] == [[], []]
    assert run("SELECT 1 FROM thoughts WHERE entry_id = :id", id=entry["id"]) == []


def test_only_the_author_can_hide_or_take_back(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    thought = share(asha, circle, "He lied.")["thoughts"][0]
    path = f"/circles/{circle['id']}/thoughts/{thought['id']}"

    # Not even the one who started the circle
    for response in (hana.ask("PATCH", path, hidden=True), hana.ask("DELETE", path)):
        assert error(response) == (404, "not_found")

    for hidden in (True, False):
        assert asha.ask("PATCH", path, hidden=hidden).json()["thoughts"][0]["hidden"] is hidden
        assert seen_by(hana)[0]["thoughts"][0]["hidden"] is hidden
    assert asha.ask("DELETE", path).status_code == 204
    assert error(asha.ask("DELETE", path)) == (404, "not_found")
    assert seen_by(hana)[0]["thoughts"] == []
    assert len(asha.ask("GET", "/books").json()) == 1


def spoiler_answers(*chances: float) -> list[Any]:
    """A Sarvam that costs credits, and finds each thought this likely to be a spoiler."""
    asked: list[Any] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        asked.append(body)
        answers = {str(n): {"type": "noul", "noul": chance} for n, chance in enumerate(chances)}
        usage = {"input_tokens": 90, "output_tokens": 0}
        return httpx2.Response(200, json={"answers": answers, "usage": usage})

    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(answer))
    return asked


def picked(one: Person, *words: str) -> list[dict[str, str]]:
    app.state.sarvam = create_fake_sarvam()
    return [{"entry_id": one.read(words=text)["id"], "text": text} for text in words]


def test_blurt_hides_what_looks_like_a_spoiler(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    thoughts = picked(hana, "He dies.", "I love it.", "She may leave.")
    asked = spoiler_answers(0.9, 0.05, 0.35)

    shared = hana.ask("POST", f"/circles/{circle['id']}/thoughts", thoughts=thoughts).json()

    assert [one["hidden"] for one in shared["thoughts"]] == [True, False, True]
    [body] = asked
    assert body["model"] == "sarvam-prism"
    assert [
        one["instructions"].endswith(text)
        for one, text in zip(
            body["questions"].values(), ("He dies.", "I love it.", "She may leave."), strict=True
        )
    ] == [True] * 3
    # Sent again, nothing is asked or changed
    again = hana.ask("POST", f"/circles/{circle['id']}/thoughts", thoughts=thoughts).json()
    assert again == shared
    assert len(asked) == 1


@pytest.mark.parametrize("hidden", [True, False])
def test_what_the_reader_chose_comes_first(person: People, hidden: bool) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    thoughts = picked(hana, "He dies.")
    asked = spoiler_answers(0.9)

    path = f"/circles/{circle['id']}/thoughts"
    shared = hana.ask("POST", path, thoughts=thoughts, hidden=hidden).json()

    assert shared["thoughts"][0]["hidden"] is hidden
    assert asked == []


@pytest.mark.parametrize(
    "problem",
    [
        httpx2.Response(500, json={"error": {"code": "internal_server_error"}}),
        httpx2.Response(200, json={"answers": {}}),
        httpx2.ConnectError("down"),
    ],
)
def test_if_blurt_cannot_look_it_is_shared_but_hidden(
    person: People, problem: httpx2.Response | Exception
) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    thoughts = picked(hana, "I love it.")

    def fail(_: httpx2.Request) -> httpx2.Response:
        if isinstance(problem, Exception):
            raise problem
        return problem

    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(fail))

    shared = hana.ask("POST", f"/circles/{circle['id']}/thoughts", thoughts=thoughts)

    assert shared.status_code == 200
    assert shared.json()["thoughts"][0]["hidden"] is True


def test_nobody_can_use_up_our_credits_with_spoilers(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    make_friends(hana, asha)
    circle = start(hana, asha)
    app.state.spoiler_checks = SpoilerChecks(each_reader=1, everyone=2)
    path = f"/circles/{circle['id']}/thoughts"
    hers, his = picked(hana, "One.", "Two."), picked(asha, "Three.", "Four.")
    asked = spoiler_answers(0.0)

    for one, thought in ((hana, hers[0]), (hana, hers[1]), (asha, his[0]), (asha, his[1])):
        one.ask("POST", path, thoughts=[thought])

    assert len(asked) == 2
    hidden = {one["text"]: one["hidden"] for one in seen_by(hana)[0]["thoughts"]}
    assert hidden == {"One.": False, "Two.": True, "Three.": False, "Four.": True}


def test_the_free_fake_hides_an_ending(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")

    shared = share(hana, start(hana, asha), "He died at the end.", "I love it.")

    assert [one["hidden"] for one in shared["thoughts"]] == [True, False]


def test_only_so_many_thoughts(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(circles, "MOST_SHARED", 2)
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    share(hana, circle, "One.")

    refused = share(hana, circle, "Two.", "Three.", status=422)

    assert "2 thoughts" in refused["error"]["message"]
    assert texts(seen_by(hana)[0]) == ["One."]
    share(asha, circle, "Hers.")


def test_seen_is_only_for_this_reader(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    thought = share(asha, circle, "New!")["thoughts"][0]
    before = seen_by(asha)[0]["seen_at"]
    assert seen_by(hana)[0]["seen_at"] < thought["created_at"]

    assert hana.ask("POST", f"/circles/{circle['id']}/seen").status_code == 204

    assert seen_by(hana)[0]["seen_at"] > thought["created_at"]
    assert seen_by(asha)[0]["seen_at"] == before


def test_an_invite_brings_someone_into_the_circle(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    circle = start(hana, asha, ravi)
    meera = person("Meera")
    # Any member can invite
    code = asha.invite(circle["id"])

    opened = meera.ask("POST", "/invites/open", code=code).json()
    assert opened == {
        "from_name": "Asha",
        "circle_name": "Slow readers",
        "book": BOOK,
        "people": 3,
    }
    assert seen_by(meera) == []
    for _ in range(2):
        accepted = meera.accept(code).json()
        assert accepted == {"friend_id": asha.id, "circle_id": circle["id"]}

    assert names(seen_by(meera)[0]) == ["Hana", "Asha", "Ravi"]
    assert names(seen_by(hana)[0]) == ["Asha", "Ravi", "Meera"]
    # A friend of who invited her, and of nobody else
    assert [one["name"] for one in meera.friends()] == ["Asha"]
    assert "Meera" not in [one["name"] for one in hana.friends()]


def test_who_joins_later_does_not_see_what_was_shared_before(person: People) -> None:
    """Hana shared it with Asha, and never agreed to show it to someone Asha knows."""
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    share(hana, circle, "Only for Asha.")
    meera = person("Meera")

    meera.accept(asha.invite(circle["id"]))
    assert texts(seen_by(meera)[0]) == []
    share(hana, circle, "For everyone.")

    assert texts(seen_by(meera)[0]) == ["For everyone."]
    assert texts(seen_by(asha)[0]) == ["For everyone.", "Only for Asha."]
    # Leaving and coming back does not show more
    meera.ask("DELETE", f"/circles/{circle['id']}/members/me")
    meera.accept(asha.invite(circle["id"]))
    assert texts(seen_by(meera)[0]) == []


def test_a_circle_of_two_that_grows_gets_a_name(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha, book={"title": "A very long title " * 5, "author": "A"})

    person("Meera").accept(hana.invite(circle["id"]))

    [grown] = seen_by(hana)
    assert grown["name"] == ("A very long title " * 5)[:40].strip()
    assert hana.ask("PATCH", f"/circles/{circle['id']}", name="Us three").status_code == 200


def test_a_full_circle_takes_nobody(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.services.friends.MOST_PEOPLE", 3)
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    code = hana.invite(circle["id"])
    people = [person(f"Person {number}") for number in range(4)]

    # The last place, at the same moment
    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda one: one.accept(code), people))

    assert sorted(answer.status_code for answer in answers) == [200, 409, 409, 409]
    assert len(seen_by(hana)[0]["members"]) == 2
    late = next(one for one, answer in zip(people, answers, strict=True) if answer.is_error)
    assert error(late.accept(code)) == (409, "circle_full")
    # Nothing of it happened, so they are not friends either
    assert late.friends() == []
    assert error(hana.ask("POST", "/invites", circle_id=circle["id"])) == (409, "circle_full")


def test_leaving_takes_their_thoughts_and_invites_along(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    circle = start(hana, asha, ravi)
    share(asha, circle, "Hers.")
    share(hana, circle, "Mine.")
    from_asha, from_hana = asha.invite(circle["id"]), hana.invite(circle["id"])

    assert asha.ask("DELETE", f"/circles/{circle['id']}/members/me").status_code == 204

    assert seen_by(asha) == []
    [left] = seen_by(ravi)
    assert (names(left), texts(left)) == (["Hana"], ["Mine."])
    meera = person("Meera")
    assert error(meera.accept(from_asha)) == (404, "not_found")
    assert meera.accept(from_hana).status_code == 200
    # They are still friends
    assert "Asha" in [one["name"] for one in hana.friends()]


def test_only_who_started_it_can_remove_others(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    circle = start(hana, asha, ravi)
    share(ravi, circle, "His.")
    code = asha.invite(circle["id"])
    ravi_there = f"/circles/{circle['id']}/members/{ravi.id}"

    assert error(asha.ask("DELETE", ravi_there)) == (404, "not_found")
    assert hana.ask("DELETE", ravi_there).status_code == 204
    assert error(hana.ask("DELETE", ravi_there)) == (404, "not_found")

    assert seen_by(ravi) == []
    assert (names(seen_by(hana)[0]), texts(seen_by(hana)[0])) == (["Asha"], [])
    # Not with a link from someone else either
    assert error(ravi.accept(code)) == (404, "not_found")


def test_who_joined_first_takes_over(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    circle = start(hana, asha, ravi)

    hana.ask("DELETE", f"/circles/{circle['id']}/members/{hana.id}")

    assert seen_by(asha)[0]["started_by_me"] is True
    assert seen_by(ravi)[0]["started_by_me"] is False
    assert asha.ask("DELETE", f"/circles/{circle['id']}/members/{ravi.id}").status_code == 204


def test_the_last_one_can_invite_someone_or_close_it(person: People) -> None:
    hana = person("Hana")
    [asha] = friends_of(hana, person, "Asha")
    circle = start(hana, asha)
    asha.ask("DELETE", f"/circles/{circle['id']}/members/me")
    [alone] = seen_by(hana)
    assert (alone["members"], alone["name"]) == ([], None)

    person("Meera").accept(hana.invite(circle["id"]))
    [pair] = seen_by(hana)
    assert (names(pair), pair["name"]) == (["Meera"], None)

    for member in (pair["members"][0]["id"], "me"):
        hana.ask("DELETE", f"/circles/{circle['id']}/members/{member}")
    assert seen_by(hana) == []
    assert run("SELECT 1 FROM circles WHERE id = :id", id=circle["id"]) == []


def test_no_longer_friends_ends_only_a_circle_of_two(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    pair, three = start(hana, asha), start(hana, asha, ravi)
    share(asha, pair, "Ours.")

    hana.ask("DELETE", f"/friends/{asha.id}")

    for one in (hana, asha):
        assert [circle["id"] for circle in seen_by(one)] == [three["id"]]
    assert run("SELECT 1 FROM thoughts WHERE circle_id = :id", id=pair["id"]) == []


def test_deleting_everything_leaves_circles_in_order(person: People) -> None:
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    three, pair = start(hana, asha, ravi), start(hana, asha)
    share(hana, three, "Mine.")
    alone = start(hana, ravi)
    ravi.ask("DELETE", f"/circles/{alone['id']}/members/me")

    assert hana.ask("DELETE", "/me").status_code == 204

    left = {one["id"]: one for one in seen_by(asha)}
    assert left.keys() == {three["id"], pair["id"]}
    assert left[three["id"]]["started_by_me"] is True
    assert (names(left[three["id"]]), texts(left[three["id"]])) == (["Ravi"], [])
    assert left[pair["id"]]["members"] == []
    # Nobody was left in this one
    assert run("SELECT 1 FROM circles WHERE id = :id", id=alone["id"]) == []


@pytest.mark.parametrize("_", range(3))
def test_people_who_act_at_the_same_moment_never_block(person: People, _: int) -> None:
    people = [person(f"Person {number}") for number in range(4)]
    pairs = [(one, other) for one in people for other in people if one is not other]
    for one, other in pairs:
        one.accept(other.invite())
    entries = {one.id: one.read(words="He lied.") for one in people}

    def act(number: int) -> int:
        one, other = pairs[number % len(pairs)]
        if number % 7 == 6:
            return one.ask("DELETE", f"/friends/{other.id}").status_code
        started = one.ask("POST", "/circles", book=GODAN, member_ids=[other.id])
        if started.is_error:
            return started.status_code
        base = f"/circles/{started.json()['id']}"
        if number % 5 == 4:
            return one.ask("DELETE", f"{base}/members/me").status_code
        thoughts = [{"entry_id": entries[one.id]["id"], "text": "He lied."}]
        return one.ask("POST", f"{base}/thoughts", thoughts=thoughts).status_code

    with ThreadPoolExecutor(12) as pool:
        answers = set(pool.map(act, range(72)))
        left = list(pool.map(lambda one: one.ask("DELETE", "/me").status_code, people))

    assert answers <= {200, 204, 404}
    assert left == [204] * 4
    nobody = "SELECT 1 FROM circles WHERE id NOT IN (SELECT circle_id FROM circle_members)"
    assert run(nobody) == []


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", ""),
        ("POST", ""),
        ("PATCH", f"/{uuid4()}"),
        ("DELETE", f"/{uuid4()}/members/me"),
        ("POST", f"/{uuid4()}/seen"),
        ("POST", f"/{uuid4()}/thoughts"),
        ("PATCH", f"/{uuid4()}/thoughts/{uuid4()}"),
        ("DELETE", f"/{uuid4()}/thoughts/{uuid4()}"),
    ],
)
def test_everything_needs_a_token(client: TestClient, method: str, path: str) -> None:
    assert client.request(method, f"/v1/circles{path}", json={}).status_code == 401


def test_names_and_thoughts_are_not_in_our_logs_or_the_dashboard(
    person: People, caplog: pytest.LogCaptureFixture
) -> None:
    run("DELETE FROM requests")
    run("DELETE FROM sarvam_calls")
    hana = person("Hana")
    asha, ravi = friends_of(hana, person, "Asha", "Ravi")
    with caplog.at_level(logging.DEBUG):
        circle = start(hana, asha, ravi, name="Private readers")
        share(hana, circle, "A private thought.")

    rows = str(run("SELECT * FROM requests")) + str(run("SELECT * FROM sarvam_calls"))
    assert "spoilers" in rows
    for place in (caplog.text, rows):
        assert "rivate" not in place
