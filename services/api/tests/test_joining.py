"""A guest's journal joins the one of their email, after a yes. Nobody can undo it, so nothing may
get lost, and a failure halfway must change nothing."""

import asyncio
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Event
from time import monotonic, sleep
from typing import Any
from uuid import UUID, uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.clients.mail import FAKE_CODE
from app.core.settings import load_settings
from app.main import app
from app.repositories import entries, joining, recaps
from app.repositories.tables import Base, Recap
from app.services.blurts import Window
from app.services.limits import BlurtLimits, CodeLimits
from app.services.takeaways import Notes
from tests.people import GODAN, Person, error, make_friends, new_person, run
from tests.test_delete_me import Guest, fill_a_journal, new_guest, tables_with

pytestmark = pytest.mark.usefixtures("tables")

MALGUDI = {"title": "Malgudi Days", "author": "R. K. Narayan"}


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def owner(client: TestClient) -> Person:
    """Has an email, and uses Blurt on their phone."""
    someone = new_person(client, "Asha")
    log_in(someone, email_of(someone))
    return someone


@pytest.fixture
def guest(client: TestClient) -> Person:
    """The same person on a laptop, before they log in."""
    return new_person(client, "")


def email_of(owner: Person | Guest) -> str:
    return f"{owner.id}@example.com"


def log_in(who: Person, email: str, **more: object) -> Any:
    """Ask for a code, and send it. `join` is their yes."""
    app.state.code_limits = CodeLimits(
        each_email=9, each_device=9, each_address=9, everyone=9, seconds_between=0
    )
    assert who.ask("POST", "/me/login/code", email=email).status_code == 204
    response = enter(who, email, **more)
    assert response.status_code == 200, response.text
    return response.json()


def enter(who: Person, email: str, **more: object) -> httpx2.Response:
    return who.ask("POST", "/me/login", email=email, code=FAKE_CODE, **more)


def join(guest: Person, owner: Person) -> dict[str, str]:
    """Returns the new ID of each book that was in both."""
    answer = log_in(guest, email_of(owner), join=True)
    assert (answer["joined"], answer["needs_yes"]) == (True, None)
    return {book["from"]: book["to"] for book in answer["moved_books"]}


def books(who: Person) -> dict[str, Any]:
    return {book["title"]: book for book in who.ask("GET", "/books").json()}


def words(who: Person, book_id: str) -> list[str]:
    found = who.ask("GET", f"/books/{book_id}/entries").json()
    return [entry["transcript"] for entry in found]


def post(who: Person, words: str) -> Any:
    app.state.blurt_limits = BlurtLimits()
    response = who.ask(
        "POST", "/blurts", client_id=str(uuid4()), book={"title": "A book"}, text=words
    )
    assert response.status_code == 201, response.text
    return response.json()


def everything() -> dict[str, list[str]]:
    """All rows of all tables, except numbers about requests."""
    tables = Base.metadata.tables.keys() - {"requests", "sarvam_calls"}
    return {
        table: sorted(row[0] for row in run(f"SELECT {table}::text FROM {table}"))
        for table in tables
    }


def test_all_of_it_moves(client: TestClient) -> None:
    phone, laptop = new_guest(client), new_guest(client)
    fill_a_journal(client, phone)
    saved = fill_a_journal(client, laptop, logs_in=False)
    guest_id, book_id, entry_id, recent, whole_book, *pins = saved
    # Without this, the test could pass because it looked in the wrong place
    about_people = tables_with(guest_id)
    assert {"books", "pins", "friendships", "invites", "circle_members"} < about_people
    counts = {table: len(rows) for table, rows in everything().items()}
    asha = Person(client, laptop.id, laptop.headers)

    answer = log_in(asha, email_of(phone), join=True)

    # Nothing about the guest is left, and everything they said is there
    assert tables_with(guest_id) == set()
    [moved] = answer["moved_books"]
    assert moved["from"] == book_id
    assert tables_with(book_id) == set()
    assert [tables_with(pin) for pin in pins] == [{"pins"}] * len(pins)
    assert tables_with(entry_id) == {"entries", "pins", "thoughts"}
    # Both recaps told only a part of the book now
    assert [tables_with(recap) for recap in (recent, whole_book)] == [set(), set()]
    lost = {
        table: counts[table] - len(rows)
        for table, rows in everything().items()
        if len(rows) != counts[table]
    }
    # One person and one book less, and what each person has only once
    assert lost == {
        **{"readers": 1, "books": 1, "recaps": 4, "profiles": 1, "blurt_names": 1},
        **{"speech_use": 1, "recap_use": 1, "photo_use": 1},
    }
    [book] = asha.ask("GET", "/books").json()
    assert (book["id"], book["entry_count"]) == (moved["to"], 2)
    assert len(asha.ask("GET", "/pins").json()) == 4
    assert len(asha.friends()) == 2
    assert len(asha.ask("GET", "/circles").json()) == 2
    assert sum(blurt["mine"] for blurt in asha.ask("GET", "/blurts").json()["blurts"]) == 2


def test_a_failure_halfway_changes_nothing(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    phone, laptop = new_guest(client), new_guest(client)
    fill_a_journal(client, phone)
    fill_a_journal(client, laptop, logs_in=False)
    asha = Person(client, laptop.id, laptop.headers)
    assert log_in(asha, email_of(phone))["needs_yes"] == {"books": 1}
    before = everything()

    async def fail(*_: object) -> None:
        raise RuntimeError

    # The last thing that a join does
    with monkeypatch.context() as broken:
        broken.setattr(joining, "_fill_settings", fail)
        response = enter(asha, email_of(phone), join=True)

    assert error(response) == (500, "server_error")
    assert everything() == before
    assert len(asha.ask("GET", "/books").json()) == 1
    # The same code still works
    assert enter(asha, email_of(phone), join=True).json()["joined"] is True


def test_books_that_only_the_guest_has_keep_their_id(guest: Person, owner: Person) -> None:
    owner.read(GODAN)
    entry = guest.read(MALGUDI, "The boy hid his school report.")

    assert join(guest, owner) == {}

    for device in (guest, owner):
        assert books(device).keys() == {"Godan", "Malgudi Days"}
        assert books(device)["Malgudi Days"]["id"] == entry["book_id"]
        assert words(device, entry["book_id"]) == ["The boy hid his school report."]


def test_the_same_book_becomes_one(guest: Person, owner: Person) -> None:
    first = guest.read(words="First, on the laptop.")
    second = owner.read(words="Then, on the phone.")
    third = guest.read(words="Last, on the laptop.")
    guest.ask("PATCH", f"/books/{first['book_id']}", hidden_from_friends=True)
    run("UPDATE books SET pages = 320 WHERE id = :id", id=first["book_id"])
    pin = guest.ask("POST", "/pins", client_id="a", text="A wish.", entry_id=first["id"]).json()

    assert join(guest, owner) == {first["book_id"]: second["book_id"]}

    [book] = owner.ask("GET", "/books").json()
    assert book["id"] == second["book_id"]
    assert words(owner, book["id"]) == [
        "Last, on the laptop.",
        "Then, on the phone.",
        "First, on the laptop.",
    ]
    # Hiding it in one place was a wish
    assert book["hidden_from_friends"] is True
    assert book["pages"] == 320
    assert book["last_read_at"] == third["created_at"]
    [moved] = owner.ask("GET", "/pins").json()
    assert (moved["id"], moved["book_id"], moved["entry_id"]) == (
        pin["id"],
        book["id"],
        first["id"],
    )
    assert owner.ask("GET", f"/books/{first['book_id']}/entries").status_code == 404


def test_names_that_the_app_made_up_twice_lose_nothing(guest: Person, owner: Person) -> None:
    for who in (guest, owner):
        book = who.ask("POST", "/books", **GODAN).json()["id"]
        saved = who.client.post(
            f"/v1/books/{book}/entries",
            headers=who.headers,
            data={"text": f"Said by {who.id}", "client_id": "same", "chapter": "1"},
        )
        assert saved.status_code == 201
        who.ask("POST", "/pins", client_id="same", text=f"Pinned by {who.id}")
        who.ask("POST", "/blurts", client_id="same", book={"title": "A book"}, text="I loved it.")

    join(guest, owner)

    both = {f"by {guest.id}", f"by {owner.id}"}
    assert {line[5:] for line in words(owner, books(owner)["Godan"]["id"])} == both
    assert {pin["text"][7:] for pin in owner.ask("GET", "/pins").json()} == both
    blurts = run("SELECT client_id FROM blurts WHERE author_id = :id", id=owner.id)
    assert len(blurts) == 2


def test_only_recaps_that_miss_something_are_made_again(guest: Person, owner: Person) -> None:
    alone, both = guest.read(MALGUDI)["book_id"], owner.read(GODAN)["book_id"]
    untouched = owner.read({"title": "Ponniyin Selvan", "author": "Kalki"})["book_id"]
    made = {
        book: who.ask("POST", f"/books/{book}/recaps", scope="recent").json()["id"]
        for who, book in ((guest, alone), (owner, both), (owner, untouched))
    }
    guest.read(GODAN)

    join(guest, owner)

    def recap(book: str) -> httpx2.Response:
        return owner.ask("POST", f"/books/{book}/recaps", scope="recent")

    for book in (alone, untouched):
        assert (recap(book).status_code, recap(book).json()["id"]) == (200, made[book])
    assert recap(both).status_code == 201


def test_a_book_without_entries_costs_no_recap(guest: Person, owner: Person) -> None:
    book = owner.read(GODAN)["book_id"]
    recap = owner.ask("POST", f"/books/{book}/recaps", scope="recent").json()["id"]
    guest.ask("POST", "/books", **GODAN)

    join(guest, owner)

    assert owner.ask("POST", f"/books/{book}/recaps", scope="recent").json()["id"] == recap


def test_a_circle_with_both_has_them_once(client: TestClient, guest: Person, owner: Person) -> None:
    friend = new_person(client, "Ravi")
    guest.ask("PATCH", "/me/profile", name="Asha on a laptop")
    for one, other in ((friend, guest), (friend, owner), (guest, owner)):
        make_friends(one, other)
    started = guest.ask("POST", "/circles", book=GODAN, member_ids=[friend.id], name="Us").json()
    friend_said = friend.read(words="He sold the cow.")
    share(friend, started["id"], friend_said)
    assert owner.accept(friend.invite(started["id"])).status_code == 200
    for who, said in ((guest, "On the laptop."), (owner, "On the phone.")):
        share(who, started["id"], who.read(words=said))

    join(guest, owner)

    [circle] = owner.ask("GET", "/circles").json()
    assert [member["name"] for member in circle["members"]] == ["Ravi"]
    # The guest started it, and was there when the first thought came
    assert circle["started_by_me"] is True
    assert len(circle["thoughts"]) == 3
    assert sum(thought["author_id"] is None for thought in circle["thoughts"]) == 2
    [seen] = friend.ask("GET", "/circles").json()
    assert [(one["id"], one["name"]) for one in seen["members"]] == [(owner.id, "Asha")]
    assert {one["author_name"] for one in seen["thoughts"]} == {None, "Asha"}


def share(who: Person, circle_id: str, entry: Any) -> None:
    thoughts = [{"entry_id": entry["id"], "text": entry["transcript_shown"], "hidden": False}]
    response = who.ask("POST", f"/circles/{circle_id}/thoughts", thoughts=thoughts)
    assert response.status_code == 200, response.text


def test_friends_of_both(client: TestClient, guest: Person, owner: Person) -> None:
    guest.ask("PATCH", "/me/profile", name="Asha on a laptop")
    shared, only_guest = new_person(client, "Ravi"), new_person(client, "Meena")
    make_friends(shared, guest)
    make_friends(shared, owner)
    make_friends(only_guest, guest)
    # The same person, who once tried it with two devices
    make_friends(guest, owner)
    invite = guest.invite()

    join(guest, owner)

    assert {friend["id"] for friend in owner.friends()} == {shared.id, only_guest.id}
    for friend in (shared, only_guest):
        assert [one["id"] for one in friend.friends()] == [owner.id]
    # A link that they sent before still works, and not for themselves
    assert new_person(client, "Kiran").accept(invite).json()["friend_id"] == owner.id
    assert error(owner.accept(invite)) == (422, "invalid_input")


@pytest.mark.parametrize("owner_has_a_name", [True, False])
def test_blurts_have_one_made_up_name(guest: Person, owner: Person, owner_has_a_name: bool) -> None:
    names = {"guest": post(guest, "I loved it.")["name"]}
    if owner_has_a_name:
        names["owner"] = post(owner, "I cried.")["name"]

    join(guest, owner)

    mine = [one for one in owner.ask("GET", "/blurts").json()["blurts"] if one["mine"]]
    assert len(mine) == len(names)
    assert {one["name"] for one in mine} == {names.get("owner", names["guest"])}
    # And for the next one
    assert post(owner, "I read it twice.")["name"] == names.get("owner", names["guest"])


def test_the_window_remembers_what_postgres_says(
    client: TestClient, guest: Person, owner: Person
) -> None:
    """It is in memory. If it forgot something, people would see it until the next start."""
    other, hider = new_person(client, "Ravi"), new_person(client, "Meena")
    by = {who.id: post(who, "I loved it.")["id"] for who in (guest, owner, other)}
    for who, blurt in ((guest, by[owner.id]), (owner, by[guest.id]), (guest, by[other.id])):
        assert who.ask("POST", f"/blurts/{blurt}/felt").status_code == 204
    for who in (other, hider):
        assert who.ask("POST", f"/blurts/{by[guest.id]}/felt").status_code == 204
    report = {"reason": "rude"}
    assert guest.ask("POST", f"/blurts/{by[owner.id]}/reports", **report).status_code == 204
    assert guest.ask("POST", f"/blurts/{by[other.id]}/reports", **report).status_code == 204
    assert hider.ask("POST", f"/blurts/{by[guest.id]}/hide-person").status_code == 200
    assert owner.ask("POST", f"/blurts/{by[guest.id]}/hide-person").status_code == 200
    before = other.ask("GET", "/blurts").json()

    join(guest, owner)

    def remembers(window: Any) -> list[object]:
        """Without what other tests left behind."""
        ours = {UUID(blurt) for blurt in by.values()}
        us = {UUID(one.id) for one in (guest, owner, other, hider)}
        return [
            [blurt for blurt in window._blurts.values() if blurt.id in ours],
            {blurt: who for blurt, who in window._felt.items() if who and blurt in ours},
            {who: seen for who, seen in window._reported.items() if seen and who in us},
            {who: seen for who, seen in window._hidden_people.items() if seen and who in us},
        ]

    fresh = Window(app.state.sessions)
    assert client.portal is not None
    client.portal.call(fresh.refresh)
    assert remembers(app.state.window) == remembers(fresh)
    felt = fresh._felt
    assert felt[UUID(by[guest.id])] == {UUID(other.id), UUID(hider.id)}
    assert felt[UUID(by[owner.id])] == set()
    assert felt[UUID(by[other.id])] == {UUID(owner.id)}
    # They see their own again, and whoever hid the guest sees neither
    seen = {one["id"]: one["mine"] for one in owner.ask("GET", "/blurts").json()["blurts"]}
    assert (seen[by[guest.id]], seen[by[owner.id]], by[other.id] in seen) == (True, True, False)
    hidden = {one["id"] for one in hider.ask("GET", "/blurts").json()["blurts"]}
    assert not hidden & {by[guest.id], by[owner.id]}
    # Open apps hear of it
    news = other.ask("GET", f"/blurts?after={before['newest']}").json()
    assert by[guest.id] in {one["id"] for one in news["blurts"]}


def test_settings_fill_only_what_is_empty(guest: Person, owner: Person) -> None:
    owner.ask("PATCH", "/me", language="hi-IN")
    guest.ask("PATCH", "/me", language="ta-IN", voice="man")
    guest.ask("PATCH", "/me/profile", name="Another name", line="I read at night.")

    # There is nothing else, so there is nothing to ask
    assert log_in(guest, email_of(owner))["joined"] is True

    settings = owner.ask("GET", "/me").json()
    assert (settings["language"], settings["voice"]) == ("hi-IN", "man")
    profile = owner.ask("GET", "/me/profile").json()
    assert (profile["name"], profile["line"]) == ("Asha", "I read at night.")


def test_a_whole_card_moves_if_there_is_none(client: TestClient, guest: Person) -> None:
    owner = new_person(client, "")
    log_in(owner, email_of(owner))
    guest.ask("PATCH", "/me/profile", name="Asha", card_colours="dream", card_picture="letter")
    card = guest.ask("GET", "/me/profile").json()

    log_in(guest, email_of(owner))

    assert owner.ask("GET", "/me/profile").json() == card


def test_the_same_call_again_says_which_books_moved(guest: Person, owner: Person) -> None:
    """The app needs them to send what still waits on the device."""
    guest.read()
    owner.read()
    first = log_in(guest, email_of(owner), join=True)

    again = enter(guest, email_of(owner), join=True).json()

    assert len(first["moved_books"]) == 1
    assert again == first
    assert books(owner)["Godan"]["entry_count"] == 2


def test_more_than_a_limit_stays(
    guest: Person, owner: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("app.services.books.MAX_BOOKS", 1)
    guest.read(GODAN)
    owner.read(MALGUDI)

    join(guest, owner)

    assert books(owner).keys() == {"Godan", "Malgudi Days"}
    # They can add no more, and what they have still works
    new = owner.ask("POST", "/books", title="Another", author="Someone")
    assert error(new) == (422, "invalid_input")
    assert owner.read(GODAN)["book_id"] == books(owner)["Godan"]["id"]


def test_two_guests_join_at_the_same_moment(client: TestClient, owner: Person) -> None:
    owner.read(words="On the phone.")
    guests = [new_person(client, "") for _ in range(3)]
    for number, one in enumerate(guests):
        one.read(words=f"On device {number}.")
        one.read(MALGUDI, f"On device {number} too.")
        log_in(one, email_of(owner))

    with ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda one: enter(one, email_of(owner), join=True), guests))

    assert [answer.status_code for answer in answers] == [200] * 3
    shelf = books(owner)
    assert {title: book["entry_count"] for title, book in shelf.items()} == {
        "Godan": 4,
        "Malgudi Days": 3,
    }


def test_an_entry_that_is_being_saved_comes_too(guest: Person, owner: Person) -> None:
    """Postgres has it, but nobody else can see it yet. Without a wait, it would be deleted with
    the book."""
    old = guest.read(words="Before.")["book_id"]
    owner.read(words="On the phone.")
    log_in(guest, email_of(owner))
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as saving, ThreadPoolExecutor(1) as pool:
        saving.execute(
            text(
                "INSERT INTO entries (id, book_id, client_id, chapter, transcript,"
                " transcript_shown, takeaways, mood)"
                " VALUES (gen_random_uuid(), :book, 'late', '', 'Just now.', '', '[]', 'calm')"
            ),
            {"book": old},
        )
        joining_now = pool.submit(enter, guest, email_of(owner), join=True)
        wait_until_someone_waits()
        assert not joining_now.done()
        saving.commit()
        answer = joining_now.result(10)
    engine.dispose()

    assert answer.json()["joined"] is True
    assert sorted(words(owner, books(owner)["Godan"]["id"])) == [
        "Before.",
        "Just now.",
        "On the phone.",
    ]


def wait_until_someone_waits() -> None:
    end = monotonic() + 10
    while not run("SELECT 1 FROM pg_stat_activity WHERE wait_event_type = 'Lock'"):
        assert monotonic() < end, "Nobody waited"
        sleep(0.02)


def test_an_entry_that_comes_too_late_can_be_sent_again(
    guest: Person, owner: Person, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Someone talks, and logs in while we still write their takeaways."""
    old = guest.read(words="Before.")["book_id"]
    owner.read(words="On the phone.")
    log_in(guest, email_of(owner))
    writing, joined = Event(), Event()

    async def write(*_: object, **__: object) -> Notes:
        writing.set()
        await asyncio.to_thread(joined.wait, 10)
        return Notes([], "calm", False)

    monkeypatch.setattr("app.services.takeaways.write", write)

    def send(book: str) -> httpx2.Response:
        data = {"text": "While I logged in.", "client_id": "late", "chapter": "1"}
        return guest.client.post(f"/v1/books/{book}/entries", headers=guest.headers, data=data)

    with ThreadPoolExecutor(1) as pool:
        sending = pool.submit(send, old)
        try:
            assert writing.wait(10)
            [moved] = enter(guest, email_of(owner), join=True).json()["moved_books"]
        finally:
            joined.set()
        assert error(sending.result(10)) == (404, "not_found")

    assert send(moved["to"]).status_code == 201
    assert "While I logged in." in words(owner, moved["to"])


@pytest.mark.parametrize("arrives", ["before", "after"])
def test_a_recap_that_misses_older_entries_is_not_saved(
    client: TestClient, owner: Person, arrives: str
) -> None:
    """It was being made while another journal came in. One that is newer is fine: the next recap
    tells it."""
    entry = owner.read()
    book = UUID(entry["book_id"])
    assert client.portal is not None
    made_from = client.portal.call(entries.find_all, app.state.sessions, book)
    hours = -1 if arrives == "before" else 1
    when = datetime.now(UTC) + timedelta(hours=hours)
    other = owner.read(words="Another one.")
    run("UPDATE entries SET created_at = :at WHERE id = :id", at=when, id=other["id"])
    recap = Recap(
        **{"book_id": book, "scope": "recent", "language": "en-IN", "text_spoken": "a"},
        **{"text_shown": "a", "audio": b"a", "seconds": 1, "newest_entry_id": made_from[0].id},
    )

    saved = client.portal.call(recaps.replace, app.state.sessions, recap, made_from)

    assert saved is (arrives == "after")
