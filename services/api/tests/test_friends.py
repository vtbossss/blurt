"""Friends. The first place where one reader can see something about another."""

import logging
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text

from app.core.settings import load_settings
from app.main import app
from app.services import friends

pytestmark = pytest.mark.usefixtures("tables")

GODAN = {"title": "Godan", "author": "Premchand", "catalogue_id": "/works/OL26112603W"}


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


@dataclass
class Person:
    client: TestClient
    id: str
    headers: dict[str, str]

    def ask(self, method: str, path: str, **body: object) -> httpx2.Response:
        return self.client.request(method, f"/v1{path}", headers=self.headers, json=body or None)

    def invite(self) -> str:
        response = self.ask("POST", "/invites")
        assert response.status_code == 201, response.text
        code: str = response.json()["code"]
        return code

    def accept(self, code: str) -> httpx2.Response:
        return self.ask("POST", "/invites/accept", code=code)

    def friends(self) -> list[Any]:
        response = self.ask("GET", "/friends")
        assert response.status_code == 200
        found: list[Any] = response.json()
        return found

    def read(self, book: dict[str, str] = GODAN, words: str = "He lied to her.") -> Any:
        """Talk about a book, with the free fake Sarvam."""
        saved = self.ask("POST", "/books", **book).json()
        response = self.client.post(
            f"/v1/books/{saved['id']}/entries",
            headers=self.headers,
            data={"text": words, "client_id": str(uuid4()), "chapter": "Secret chapter"},
        )
        assert response.status_code == 201
        return response.json()


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def person(client: TestClient) -> Callable[[str], Person]:
    def create(name: str) -> Person:
        new = client.post("/v1/readers").json()
        someone = Person(client, new["reader_id"], {"Authorization": f"Bearer {new['token']}"})
        if name:
            someone.ask("PATCH", "/me/profile", name=name)
        return someone

    return create


type People = Callable[[str], Person]


def make_friends(one: Person, other: Person) -> None:
    assert other.accept(one.invite()).status_code == 200


def error(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def test_an_invite_makes_two_people_friends_of_each_other(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    code = hana.invite()

    opened = asha.ask("POST", "/invites/open", code=code)
    assert (opened.status_code, opened.json()) == (200, {"from_name": "Hana"})
    # Opening it changes nothing
    assert hana.friends() == asha.friends() == []

    accepted = asha.accept(code)
    assert (accepted.status_code, accepted.json()) == (200, {"friend_id": hana.id})
    assert asha.friends() == [{"id": hana.id, "name": "Hana", "reading": []}]
    assert hana.friends() == [{"id": asha.id, "name": "Asha", "reading": []}]


def test_a_new_invite_works_for_a_week_and_its_code_is_not_saved(person: People) -> None:
    hana = person("Hana")

    new = hana.ask("POST", "/invites").json()

    left = datetime.fromisoformat(new["expires_at"]) - datetime.now(UTC)
    assert timedelta(days=6, hours=23) < left <= timedelta(days=7)
    assert len(new["code"]) >= 32
    assert new["code"] not in str(run("SELECT * FROM invites"))
    assert hana.invite() != new["code"]


def test_a_friend_sees_only_a_name_and_books(person: People) -> None:
    """The whole answer. If something new shows up here, think about whether friends may see it."""
    hana, asha = person("Hana"), person("Asha")
    make_friends(hana, asha)
    asha.ask("PATCH", "/me/profile", line="A secret line", card_colours="dream")
    asha.ask("POST", "/pins", client_id="a", text="A secret pin")
    entry = asha.read(words="A secret thought. It made me cry.")

    [friend] = hana.friends()

    today = datetime.now(UTC).strftime("%Y-%m-%dT00:00:00Z")
    book = GODAN | {"cover_url": None}
    assert friend == {
        "id": asha.id,
        "name": "Asha",
        "reading": [{"book": book, "last_read_at": today}],
    }
    for private in ("ecret", entry["id"], entry["book_id"], entry["mood"], "dream"):
        assert private not in str(friend)


def test_a_hidden_book_is_gone_at_once_and_can_come_back(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    make_friends(hana, asha)
    book_id = asha.read()["book_id"]
    asha.read({"title": "Another", "author": "Someone"})

    def titles() -> list[str]:
        return [one["book"]["title"] for one in hana.friends()[0]["reading"]]

    assert titles() == ["Another", "Godan"]
    asha.ask("PATCH", f"/books/{book_id}", hidden_from_friends=True)
    assert titles() == ["Another"]
    asha.ask("PATCH", f"/books/{book_id}", hidden_from_friends=False)
    assert titles() == ["Another", "Godan"]


def test_a_book_nobody_talked_about_is_not_shown(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    make_friends(hana, asha)
    asha.ask("POST", "/books", **GODAN)
    assert hana.friends()[0]["reading"] == []

    entry = asha.read()
    assert len(hana.friends()[0]["reading"]) == 1
    # Its only entry is deleted, so they have not read it as far as anyone can see
    asha.ask("DELETE", f"/entries/{entry['id']}")
    assert hana.friends()[0]["reading"] == []


def test_the_last_read_books_come_first_with_only_the_day(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    make_friends(hana, asha)
    for number in range(12):
        entry = asha.read({"title": f"Book {number}", "author": "A"})
        when = datetime(2026, 12, number + 1, 23, 59, 58, tzinfo=UTC)
        run("UPDATE entries SET created_at = :at WHERE id = :id", at=when, id=entry["id"])

    reading = hana.friends()[0]["reading"]

    assert [one["book"]["title"] for one in reading] == [f"Book {n}" for n in range(11, 1, -1)]
    assert reading[0]["last_read_at"] == "2026-12-12T00:00:00Z"


def test_each_friend_has_their_own_books(person: People) -> None:
    hana, asha, ravi = person("Hana"), person("Asha"), person("Ravi")
    make_friends(hana, asha)
    make_friends(hana, ravi)
    asha.read({"title": "Asha's book", "author": "A"})
    ravi.read({"title": "Ravi's book", "author": "A"})
    hana.read({"title": "Hana's own book", "author": "A"})

    # The newest friend first
    seen = [(one["name"], [r["book"]["title"] for r in one["reading"]]) for one in hana.friends()]

    assert seen == [("Ravi", ["Ravi's book"]), ("Asha", ["Asha's book"])]
    # A friend of a friend is not a friend
    assert [one["name"] for one in asha.friends()] == ["Hana"]


def test_a_stranger_sees_nothing(person: People) -> None:
    hana, asha, stranger = person("Hana"), person("Asha"), person("Eve")
    make_friends(hana, asha)
    asha.read()

    assert stranger.friends() == []
    assert error(stranger.ask("DELETE", f"/friends/{asha.id}")) == (404, "not_found")
    assert len(hana.friends()) == len(asha.friends()) == 1


@pytest.mark.parametrize("path", ["/invites", "/invites/accept"])
def test_a_name_is_needed(person: People, path: str) -> None:
    hana, nobody = person("Hana"), person("")
    code = hana.invite()

    refused = nobody.ask("POST", path, code=code)

    assert error(refused) == (409, "name_needed")
    assert nobody.friends() == hana.friends() == []
    # Seeing who it is from needs none, and after adding one, the same link works
    assert nobody.ask("POST", "/invites/open", code=code).status_code == 200
    nobody.ask("PATCH", "/me/profile", name="Asha")
    assert nobody.accept(code).status_code == 200


def test_a_name_that_changes_or_goes_changes_for_friends(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    make_friends(hana, asha)

    for name in ("आशा", ""):
        asha.ask("PATCH", "/me/profile", name=name)
        assert hana.friends()[0]["name"] == name


def test_accepting_twice_is_fine(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    code = hana.invite()

    answers = [asha.accept(code) for _ in range(2)] + [asha.accept(hana.invite())]

    assert [answer.json() for answer in answers] == [{"friend_id": hana.id}] * 3
    assert len(hana.friends()) == len(asha.friends()) == 1


def test_your_own_invite_is_refused(person: People) -> None:
    hana = person("Hana")

    assert error(hana.accept(hana.invite())) == (422, "invalid_input")
    assert hana.friends() == []


def works(someone: Person, code: str) -> bool:
    """Opening and accepting always agree."""
    opened = someone.ask("POST", "/invites/open", code=code)
    accepted = someone.accept(code)
    assert opened.status_code == accepted.status_code
    if opened.status_code != 200:
        assert error(opened) == error(accepted) == (404, "not_found")
    return opened.status_code == 200


@pytest.mark.parametrize("code", ["", "wrong", "x" * 200, "🙂", "a\u0000b", "' OR 1=1 --"])
def test_a_wrong_code_finds_nothing(person: People, code: str) -> None:
    person("Hana").invite()

    assert not works(person("Asha"), code)


def test_an_old_code_stops_working(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    code = hana.invite()
    run("UPDATE invites SET expires_at = now() WHERE reader_id = :id", id=hana.id)

    assert not works(asha, code)


def test_cancelling_stops_every_open_invite_and_keeps_friends(person: People) -> None:
    hana, asha, ravi = person("Hana"), person("Asha"), person("Ravi")
    first, second = hana.invite(), hana.invite()
    asha.accept(first)
    others = asha.invite()

    assert hana.ask("DELETE", "/invites").status_code == 204

    assert not works(ravi, first)
    assert not works(ravi, second)
    # Somebody else's still works
    assert works(ravi, others)
    assert [one["name"] for one in hana.friends()] == ["Asha"]
    assert works(ravi, hana.invite())


def test_a_code_works_for_only_so_many_people(
    person: People, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(friends, "MOST_USES", 2)
    hana, asha = person("Hana"), person("Asha")
    code = hana.invite()

    assert works(asha, code)
    assert works(person("Ravi"), code)
    assert not works(person("Late"), code)
    # Someone who already used it can still open it
    assert works(asha, code)


def test_only_so_many_invites_a_day(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(friends, "MOST_INVITES_A_DAY", 2)
    hana, asha = person("Hana"), person("Asha")
    hana.invite()
    hana.invite()

    assert error(hana.ask("POST", "/invites")) == (429, "daily_limit")
    # Cancelling does not give new ones
    hana.ask("DELETE", "/invites")
    assert error(hana.ask("POST", "/invites")) == (429, "daily_limit")
    asha.invite()
    # The next day, it starts again, and the old ones are cleaned up
    run(
        "UPDATE invites SET created_at = now() - interval '2 days' WHERE reader_id = :id",
        id=hana.id,
    )
    hana.invite()
    assert len(run("SELECT 1 FROM invites WHERE reader_id = :id", id=hana.id)) == 1


def test_only_so_many_friends(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(friends, "MAX_FRIENDS", 1)
    hana, asha, ravi = person("Hana"), person("Asha"), person("Ravi")
    make_friends(hana, asha)

    # Either of the two can be the one with too many
    for refused in (ravi.accept(hana.invite()), hana.accept(ravi.invite())):
        assert error(refused) == (422, "invalid_input")
        assert "1 friends" in refused.json()["error"]["message"]
    assert ravi.friends() == []


def test_removing_a_friend_works_for_both_at_once(person: People) -> None:
    hana, asha, ravi = person("Hana"), person("Asha"), person("Ravi")
    code = hana.invite()
    asha.accept(code)
    make_friends(hana, ravi)
    asha.read()

    first, second = (hana.ask("DELETE", f"/friends/{asha.id}") for _ in range(2))

    assert (first.status_code, first.content) == (204, b"")
    assert error(second) == (404, "not_found")
    assert [one["name"] for one in hana.friends()] == ["Ravi"]
    assert asha.friends() == []
    # She cannot come back with the old link, but he can invite her again
    assert not works(asha, code)
    assert works(asha, hana.invite())


def test_deleting_everything_leaves_no_friend_behind(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    code = hana.invite()
    asha.accept(code)

    assert hana.ask("DELETE", "/me").status_code == 204

    assert asha.friends() == []
    assert not works(asha, code)


def test_accepting_many_times_at_the_same_moment_is_one_friend(person: People) -> None:
    hana, asha = person("Hana"), person("Asha")
    codes = [hana.invite(), hana.invite()] * 4

    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(asha.accept, codes))

    assert {answer.status_code for answer in answers} == {200}
    assert len(hana.friends()) == len(asha.friends()) == 1


def test_the_last_place_goes_to_only_one(person: People, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(friends, "MOST_USES", 1)
    hana = person("Hana")
    code = hana.invite()
    people = [person(f"Person {number}") for number in range(6)]

    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(lambda someone: someone.accept(code), people))

    assert sorted(answer.status_code for answer in answers) == [200] + [404] * 5
    assert len(hana.friends()) == 1


HALF_A_FRIENDSHIP = """
    SELECT 1 FROM friendships one WHERE NOT EXISTS (
        SELECT 1 FROM friendships other
        WHERE other.reader_id = one.friend_id AND other.friend_id = one.reader_id
    )
"""


@pytest.mark.parametrize("_", range(3))
def test_people_who_act_on_each_other_never_block(person: People, _: int) -> None:
    """They accept, remove and leave in opposite orders, all at the same moment."""
    people = [person(f"Person {number}") for number in range(4)]
    codes = {one.id: one.invite() for one in people}
    pairs = [(one, other) for one in people for other in people if one is not other]

    def act(number: int) -> int:
        one, other = pairs[number % len(pairs)]
        if number % 5 == 4:
            return one.ask("DELETE", f"/friends/{other.id}").status_code
        return one.accept(codes[other.id]).status_code

    with ThreadPoolExecutor(12) as pool:
        answers = set(pool.map(act, range(60)))
        assert run(HALF_A_FRIENDSHIP) == []
        for one, other in pairs:
            one.accept(other.invite())
        left = list(pool.map(lambda one: one.ask("DELETE", "/me").status_code, people))

    assert answers <= {200, 204, 404}
    assert left == [204] * 4
    assert run(HALF_A_FRIENDSHIP) == []


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/invites"),
        ("DELETE", "/invites"),
        ("POST", "/invites/open"),
        ("POST", "/invites/accept"),
        ("GET", "/friends"),
        ("DELETE", f"/friends/{uuid4()}"),
    ],
)
def test_everything_needs_a_token(client: TestClient, method: str, path: str) -> None:
    assert client.request(method, f"/v1{path}", json={"code": "a"}).status_code == 401


def test_names_and_codes_are_not_in_our_logs_or_the_dashboard(
    person: People, caplog: pytest.LogCaptureFixture
) -> None:
    run("DELETE FROM requests")
    with caplog.at_level(logging.DEBUG):
        hana, asha = person("Hana Private"), person("Asha Private")
        code = hana.invite()
        asha.ask("POST", "/invites/open", code=code)
        asha.accept(code)
        hana.friends()
        hana.ask("DELETE", f"/friends/{asha.id}")

    rows = str(run("SELECT * FROM requests"))
    assert "DELETE /v1/friends/{friend_id}" in rows
    for place in (caplog.text, rows):
        assert code not in place
        assert "Private" not in place
