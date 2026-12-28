"""Everyone's short thoughts about books: posting, reading what is new, and deleting."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.settings import load_settings
from app.main import app
from app.services import blurts, readers
from app.services.blurt_names import ANIMALS, HOW_MANY, WORDS, name_and_picture
from tests.people import GODAN, Person, run

pytestmark = pytest.mark.usefixtures("tables")


@pytest.fixture
def client() -> Iterator[TestClient]:
    run("DELETE FROM blurt_names")
    with TestClient(app) as test_client:
        yield test_client
    run("DELETE FROM blurt_names")


def someone(client: TestClient) -> Person:
    new = client.post("/v1/readers").json()
    return Person(client, new["reader_id"], {"Authorization": f"Bearer {new['token']}"})


@pytest.fixture
def hana(client: TestClient) -> Person:
    return someone(client)


@pytest.fixture
def asha(client: TestClient) -> Person:
    return someone(client)


def post(person: Person, text: str = "The cow is his whole dream.", **more: object) -> Any:
    body = {"client_id": uuid4().hex, "book": GODAN, "text": text} | more
    response = person.ask("POST", "/blurts", **body)
    assert response.status_code == 201, response.text
    return response.json()


def look(person: Person, **asked: str) -> Any:
    response = person.client.get("/v1/blurts", headers=person.headers, params=asked)
    assert response.status_code == 200, response.text
    return response.json()


def texts(view: Any) -> list[str]:
    return [blurt["text"] for blurt in view["blurts"]]


def test_everyone_sees_a_blurt_but_not_who_wrote_it(hana: Person, asha: Person) -> None:
    hana.ask("PATCH", "/me/profile", name="Hana Real Name")
    posted = post(hana)

    [seen] = look(asha)["blurts"]

    assert seen == posted | {"mine": False}
    assert set(seen) == {
        *("id", "name", "picture", "book", "text", "language", "spoiler"),
        *("felt", "felt_by_me", "mine", "created_at"),
    }
    # Nobody here has Godan in our own list yet
    assert seen["book"] == {
        "title": "Godan",
        "author": "Premchand",
        "cover_url": None,
        "catalogue_id": None,
    }
    everything = asha.ask("GET", "/blurts").text
    assert hana.id not in everything
    assert "Hana Real Name" not in everything
    assert look(hana)["blurts"] == [posted]
    assert posted["mine"]


def test_a_name_stays_the_same_and_is_theirs_alone(client: TestClient) -> None:
    people = [someone(client) for _ in range(12)]

    names = [{post(person)["name"] for _ in range(2)} for person in people]

    assert all(len(one) == 1 for one in names)
    assert len(set.union(*names)) == 12


def test_when_all_names_are_taken_people_share_them(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blurts, "HOW_MANY", 2)
    for _ in range(5):
        post(someone(client))

    assert {row.number for row in run("SELECT number FROM blurt_names")} >= {0, 1, 2, 3}


def test_every_name_is_different_and_has_a_picture() -> None:
    names = {name_and_picture(number) for number in range(HOW_MANY)}

    assert (len(WORDS), len(ANIMALS), HOW_MANY) == (40, 25, 1000)
    assert len(names) == HOW_MANY
    assert ("Sleepy Peacock", "🦚") in names
    assert name_and_picture(HOW_MANY + 3) == name_and_picture(3)


@pytest.mark.parametrize(
    ("text", "language"),
    [
        ("அந்த பசுதான் அவனுடைய கனவு", "ta-IN"),
        ("ending ने shock कर दिया", None),
        ("The cow is his whole dream.", None),
    ],
)
def test_the_language_comes_from_the_letters(hana: Person, text: str, language: str | None) -> None:
    assert post(hana, text)["language"] == language


def test_the_same_one_twice_is_posted_once(hana: Person) -> None:
    first = post(hana, client_id="same")
    again = hana.ask("POST", "/blurts", client_id="same", book=GODAN, text="Something else")

    assert (again.status_code, again.json()) == (200, first)
    assert len(look(hana)["blurts"]) == 1


def test_two_people_can_use_the_same_client_id(hana: Person, asha: Person) -> None:
    post(hana, client_id="same")
    post(asha, client_id="same")

    assert len(look(hana)["blurts"]) == 2


@pytest.mark.parametrize("wrong", [{"text": " \n "}, {"text": "a" * 201}, {"book": {}}])
def test_a_wrong_one_is_refused(hana: Person, wrong: dict[str, object]) -> None:
    body = {"client_id": "a", "book": GODAN, "text": "Fine"} | wrong

    response = hana.ask("POST", "/blurts", **body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_input"
    assert look(hana)["blurts"] == []


def test_200_letters_count_after_tidying(hana: Person) -> None:
    assert post(hana, f"  {'ന' * 100}\n{'a' * 99}  ")["text"] == f"{'ന' * 100} {'a' * 99}"


def test_only_what_is_new_comes_with_after(hana: Person, asha: Person) -> None:
    post(hana, "old")
    first = look(asha)
    nothing = look(asha, after=first["newest"])
    post(hana, "one")
    post(asha, "two")
    new = look(asha, after=first["newest"])

    assert (nothing["blurts"], nothing["gone"]) == ([], [])
    assert nothing["newest"] == first["newest"]
    assert texts(new) == ["two", "one"]
    assert new["gone"] == []
    assert not new["start_again"]
    assert texts(look(asha, after=new["newest"])) == []


def test_only_the_author_can_delete_one(hana: Person, asha: Person) -> None:
    kept, wrong = post(hana, "kept"), post(hana, "wrong")
    before = look(asha)

    refused = asha.ask("DELETE", f"/blurts/{wrong['id']}")
    deleted = hana.ask("DELETE", f"/blurts/{wrong['id']}")
    again = hana.ask("DELETE", f"/blurts/{wrong['id']}")

    assert (refused.status_code, deleted.status_code, again.status_code) == (404, 204, 404)
    after = look(asha, after=before["newest"])
    assert (after["blurts"], after["gone"]) == ([], [wrong["id"]])
    assert look(asha)["blurts"] == [kept | {"mine": False}]
    assert [row.text for row in run("SELECT text FROM blurts")] == ["kept"]


def test_scrolling_down_until_the_end(
    hana: Person, asha: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blurts, "PAGE", 2)
    for number in range(5):
        post(hana, str(number))

    first = look(asha)
    second = look(asha, before=first["blurts"][-1]["id"])
    # The last one on the screen is deleted before they scroll on
    hana.ask("DELETE", f"/blurts/{second['blurts'][-1]['id']}")
    third = look(asha, before=second["blurts"][-1]["id"])
    end = look(asha, before=third["blurts"][-1]["id"])

    assert [texts(view) for view in (first, second, third, end)] == [
        ["4", "3"],
        ["2", "1"],
        ["0"],
        [],
    ]
    assert look(asha, before=str(uuid4()))["blurts"] == []


def test_only_the_newest_ones_are_kept(
    hana: Person, asha: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blurts, "KEEP", 3)
    oldest = post(hana, "0")
    before = look(asha)
    for number in range(1, 4):
        post(hana, str(number))

    after = look(asha, after=before["newest"])

    assert texts(after) == ["3", "2", "1"]
    assert after["gone"] == [oldest["id"]]
    assert texts(look(asha)) == ["3", "2", "1"]
    assert {row.text for row in run("SELECT text FROM blurts")} == {"1", "2", "3"}


def test_someone_who_missed_too_much_starts_again(
    hana: Person, asha: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blurts, "PAGE", 2)
    before = look(asha)
    for number in range(3):
        post(hana, str(number))

    after = look(asha, after=before["newest"])

    assert after["start_again"]
    assert texts(after) == ["2", "1"]


def test_we_forget_what_is_gone_after_a_while(
    hana: Person, asha: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(blurts, "REMEMBER_GONE", 1)
    posted = [post(hana, str(number)) for number in range(2)]
    before = look(asha)
    hana.ask("DELETE", f"/blurts/{posted[0]['id']}")
    between = look(asha)
    hana.ask("DELETE", f"/blurts/{posted[1]['id']}")

    assert look(asha, after=before["newest"])["start_again"]
    missed_one = look(asha, after=between["newest"])
    assert (missed_one["start_again"], missed_one["gone"]) == (False, [posted[1]["id"]])


def test_blurts_stay_after_the_backend_starts_again() -> None:
    run("DELETE FROM blurt_names")
    with TestClient(app) as client:
        hana = someone(client)
        posted = [post(hana, str(number)) for number in range(3)]
        before = look(hana)
    with TestClient(app) as client:
        hana.client = client
        after = look(hana, after=before["newest"])

        assert after["start_again"]
        assert after["blurts"] == posted[::-1]
        assert post(hana)["name"] == posted[0]["name"]
    run("DELETE FROM blurt_names")


@pytest.mark.parametrize("after", ["", "nonsense", "a.b", "a.-1", "a.99999999", "²"])
def test_an_after_that_we_never_gave_starts_again(hana: Person, after: str) -> None:
    post(hana)
    real_run = look(hana)["newest"].partition(".")[0]

    for one in (after, after.replace("a.", f"{real_run}.")):
        view = look(hana, after=one)
        assert view["start_again"]
        assert len(view["blurts"]) == 1


def test_after_and_before_do_not_go_together(hana: Person) -> None:
    response = hana.client.get(
        "/v1/blurts", headers=hana.headers, params={"after": "a", "before": str(uuid4())}
    )

    assert response.status_code == 422


def test_many_people_post_at_once(client: TestClient) -> None:
    people = [someone(client) for _ in range(8)]
    with ThreadPoolExecutor(8) as pool:
        posted = list(pool.map(post, people * 3))

    seen = look(people[0])["blurts"]
    assert {one["id"] for one in seen} == {one["id"] for one in posted}
    assert len({one["name"] for one in seen}) == 8
    in_order = run("SELECT id FROM blurts ORDER BY number DESC")
    assert [one["id"] for one in seen] == [str(row.id) for row in in_order]


def test_it_is_off_until_someone_switches_it_on(
    hana: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    blurt = post(hana)
    app.state.blurts_open = False

    for method, path, body in (
        ("GET", "/blurts", {}),
        ("POST", "/blurts", {"client_id": "a", "book": GODAN, "text": "Fine"}),
        ("DELETE", f"/blurts/{blurt['id']}", {}),
    ):
        response = hana.ask(method, path, **body)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"

    monkeypatch.delenv("BLURTS_OPEN")
    assert load_settings().blurts_open is False


def test_only_opening_the_window_counts_on_the_dashboard(hana: Person) -> None:
    newest = look(hana)["newest"]
    run("DELETE FROM requests")

    look(hana, after=newest)
    look(hana, after=newest)
    look(hana)
    hana.client.get("/v1/blurts", params={"after": newest}, headers={"Authorization": "Bearer x"})

    rows = run("SELECT endpoint, status, reader_id FROM requests ORDER BY status")
    assert [(row.endpoint, row.status) for row in rows] == [
        ("GET /v1/blurts", 200),
        ("GET /v1/blurts", 401),
    ]
    assert str(rows[0].reader_id) == hana.id


def test_we_know_who_asks_until_they_delete_everything(hana: Person) -> None:
    newest = look(hana)["newest"]

    hana.ask("DELETE", "/me")

    for after in (newest, None):
        path = f"/blurts?after={after}" if after else "/blurts"
        response = hana.ask("GET", path)
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "unauthorized"


def test_we_ask_the_database_again_after_a_while(
    hana: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(readers, "REMEMBER_SECONDS", 0)
    look(hana)
    # As if another backend deleted them
    run("DELETE FROM readers WHERE id = CAST(:id AS uuid)", id=hana.id)

    assert hana.ask("GET", "/blurts").status_code == 401


def test_apps_ask_less_often_when_many_people_look(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 100.0
    monkeypatch.setattr(blurts, "monotonic", lambda: now)
    window = blurts.Window(app.state.sessions)

    waits = []
    # How many have it open in each 30 seconds. They do as we say
    for people in (100, 3000, 9000, 9000, 9000, 50_000, 50_000, 100):
        for _ in range(people * 30 // window._ask_again_in):
            window._looks += 1
        now += 30
        window._choose_wait()
        waits.append(window._ask_again_in)

    assert waits == [10, 10, 30, 30, 30, 60, 60, 10]
