"""What keeps the public blurts safe: the checks, the limits, reports, and hiding a person."""

import asyncio
import json
from collections.abc import Callable, Iterator
from datetime import timedelta
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import NullPool
from sqlalchemy.ext.asyncio import create_async_engine

from app import look_at_reports
from app.clients import sarvam
from app.clients.sarvam import Sarvam
from app.core.settings import load_settings
from app.main import app
from app.repositories.database import create_sessions
from app.services import blurt_check, blurts, limits
from app.services.blurts import Window
from app.services.limits import BlurtLimits
from scripts import blurt_samples
from tests.people import GODAN, Person, error, new_person, run

pytestmark = pytest.mark.usefixtures("tables")

SAFE = (0.0, 0.0, 0.0, 0.0)


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    # Otherwise what our command changes shows only after 5 seconds
    monkeypatch.setattr(blurts, "REFRESH_SECONDS", 0)
    run("DELETE FROM blurt_names")
    run("DELETE FROM catalogue")
    with TestClient(app) as test_client:
        yield test_client
    run("DELETE FROM blurt_names")
    run("DELETE FROM catalogue")


@pytest.fixture
def hana(client: TestClient) -> Person:
    return new_person(client, "")


@pytest.fixture
def asha(client: TestClient) -> Person:
    return new_person(client, "")


def send(person: Person, text: str = "I cried.", **more: object) -> httpx2.Response:
    body = {"client_id": uuid4().hex, "book": GODAN, "text": text} | more
    return person.ask("POST", "/blurts", **body)


def post(person: Person, text: str = "I cried.", **more: object) -> Any:
    response = send(person, text, **more)
    assert response.status_code == 201, response.text
    return response.json()


def look(person: Person, after: str = "") -> Any:
    path = f"/blurts?after={after}" if after else "/blurts"
    response = person.ask("GET", path)
    assert response.status_code == 200
    return response.json()


def texts(person: Person) -> list[str]:
    return [blurt["text"] for blurt in look(person)["blurts"]]


def checked(*chances: float) -> list[Any]:
    """A Sarvam that costs credits. The chances are for a spoiler, rude, private and off topic."""
    asked: list[Any] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        asked.append(json.loads(request.content))
        answers = {str(n): {"type": "noul", "noul": chance} for n, chance in enumerate(chances)}
        usage = {"input_tokens": 300, "output_tokens": 0}
        return httpx2.Response(200, json={"answers": answers, "usage": usage})

    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(answer))
    return asked


def know(number: int, title: str, *others: str, cover: int | None = None) -> str:
    """Puts a book in our own list."""
    run(
        "INSERT INTO catalogue (catalogue_id, title, other_titles, author, cover_url, readers,"
        " editions, title_words, words) VALUES (:id, :title, :others, 'Its Author', :cover, 9, 1,"
        " '{}', '')",
        id=f"/works/OL{number}W",
        title=title,
        others=list(others),
        cover=cover_url(cover) if cover else None,
    )
    return f"/works/OL{number}W"


def cover_url(number: int) -> str:
    return f"https://covers.openlibrary.org/b/id/{number}-M.jpg"


# The check


def test_one_request_asks_everything(hana: Person) -> None:
    asked = checked(*SAFE)

    assert post(hana, "I cried.")["spoiler"] is False

    [body] = asked
    assert body["model"] == "sarvam-prism"
    questions = list(body["questions"].values())
    assert len(questions) == 4
    for question in questions:
        assert question["instructions"].endswith(
            "The book: Godan, by Premchand. The thought: I cried."
        )
        assert set(question["criteria"]) == {"true", "false"}
    [row] = run("SELECT job, amount_in FROM sarvam_calls ORDER BY created_at DESC LIMIT 1")
    assert (row.job, row.amount_in) == ("blurts", 300)


def test_a_likely_spoiler_is_covered(hana: Person, asha: Person) -> None:
    checked(0.35, 0, 0, 0)

    posted = post(hana, "He dies.")

    assert posted["spoiler"] is True
    [seen] = look(asha)["blurts"]
    assert (seen["spoiler"], seen["text"]) == (True, "He dies.")


@pytest.mark.parametrize(
    ("chances", "code"),
    [
        ((0, 0.5, 0, 0), "blurt_rude"),
        ((0, 0, 0.5, 0), "blurt_private"),
        ((0, 0, 0, 0.4), "blurt_off_topic"),
        ((0.9, 0.9, 0.9, 0.9), "blurt_rude"),
    ],
)
def test_what_nobody_should_see_is_refused(
    hana: Person, chances: tuple[float, ...], code: str
) -> None:
    checked(*chances)

    response = send(hana)

    assert error(response) == (422, code)
    assert response.json()["error"]["retry"] is False
    assert texts(hana) == []
    assert run("SELECT 1 FROM blurts") == []


@pytest.mark.parametrize("text", ["❤️", "5/5", "😭😭😭"])
def test_one_without_words_is_never_off_topic(hana: Person, text: str) -> None:
    checked(0, 0, 0, 0.9)

    assert post(hana, text)["text"] == text


def slow(_: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("slow")


@pytest.mark.parametrize(
    "answer",
    [
        lambda _: httpx2.Response(503, json={"error": {"code": "model_overloaded"}}),
        lambda _: httpx2.Response(402, json={"error": {"code": "insufficient_quota_error"}}),
        lambda _: httpx2.Response(200, json={"answers": {}}),
        slow,
    ],
)
def test_what_we_cannot_check_is_not_posted(
    hana: Person, answer: Callable[[httpx2.Request], httpx2.Response]
) -> None:
    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(answer))

    response = send(hana)

    assert error(response) == (503, "sarvam_unavailable")
    assert response.json()["error"]["retry"] is True
    assert texts(hana) == []


def test_a_check_that_takes_too_long(hana: Person, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(blurt_check, "WAIT_SECONDS", 0.05)

    async def answer(_: httpx2.Request) -> httpx2.Response:
        await asyncio.sleep(5)
        raise AssertionError("We should not wait this long")

    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(answer))

    assert error(send(hana)) == (503, "sarvam_unavailable")


@pytest.mark.parametrize(
    "text",
    [
        "Read it at https://example.com",
        "see www.example.in",
        "my page is example.com",
        "t.co/abc",
        "write to me@example.in",
        "pay asha@okaxis",
        "I am @asha there",
        "call 9876543210",
        "+91 98765-43210",
        "(0) 98 76 54 32 10",
        "९८७६५ ४३२१०",
        "௯௮௭௬௫௪௩௨௧௦",
    ],
)
def test_links_and_numbers_are_refused_for_free(hana: Person, text: str) -> None:
    asked = checked(*SAFE)

    assert error(send(hana, text)) == (422, "blurt_private")
    assert error(send(hana, book={"title": text})) == (422, "blurt_private")
    assert asked == []


@pytest.mark.parametrize(
    "text",
    [
        "Read in 2019, 2020 and 2021. Each time it was new.",
        "I finished it.in one night",
        "Chapter 12 of 340 pages... wow",
        "1984 is still true in 2026",
        "He paid 1,00,000 rupees for a cow?",
        "Mr. R.K. Narayan makes me smile",
    ],
)
def test_other_numbers_and_dots_are_fine(hana: Person, text: str) -> None:
    assert post(hana, text)["text"] == text


def test_the_free_fake_shows_each_answer(hana: Person) -> None:
    assert post(hana, "He died at the end.")["spoiler"] is True
    assert post(hana, "I loved it.")["spoiler"] is False
    assert error(send(hana, "You are stupid")) == (422, "blurt_rude")
    assert error(send(hana, "My neighbour Ravi is ill")) == (422, "blurt_private")
    assert error(send(hana, "Buy now!")) == (422, "blurt_off_topic")


# The book


def test_the_book_comes_from_our_own_list(hana: Person) -> None:
    known = know(7, "O Alquimista", "The Alchemist", cover=70)

    fits = post(hana, book={"title": "The Alchemist", "author": "X", "catalogue_id": known})
    wrong = post(
        hana,
        book={
            "title": "Something rude",
            "author": "Someone rude",
            "catalogue_id": known,
            "cover_url": cover_url(99),
        },
    )

    ours = {"author": "Its Author", "cover_url": cover_url(70), "catalogue_id": known}
    assert fits["book"] == ours | {"title": "The Alchemist"}
    assert wrong["book"] == ours | {"title": "O Alquimista"}


def test_our_popular_books_keep_the_cover_we_chose(hana: Person) -> None:
    picked = hana.ask("GET", "/books/popular").json()[15]

    alone = post(hana, book=picked)
    know(int(picked["catalogue_id"][9:-1]), "Pride and prejudice", cover=70)
    both = post(hana, book=picked)

    assert alone["book"] == both["book"] == picked


def test_a_book_we_do_not_know_has_no_cover(hana: Person) -> None:
    sent = {"title": "My own", "author": "Me", "catalogue_id": "/works/OL9W"}

    book = post(hana, book=sent | {"cover_url": cover_url(99)})["book"]

    assert book == {"title": "My own", "author": "Me", "cover_url": None, "catalogue_id": None}


# The limits


def test_five_a_day_for_each_person(hana: Person, asha: Person) -> None:
    checked(*SAFE)
    first = post(hana, client_id="first")
    for _ in range(4):
        post(hana)
    # Deleting one does not make room
    hana.ask("DELETE", f"/blurts/{look(hana)['blurts'][0]['id']}")

    refused = send(hana)

    assert error(refused) == (429, "daily_limit")
    assert "tomorrow" in refused.json()["error"]["message"]
    post(asha)
    # Sending an old one again is not a new one
    again = send(hana, client_id="first")
    assert (again.status_code, again.json()) == (200, first)


def test_a_refused_one_does_not_count_as_posted(hana: Person) -> None:
    app.state.blurt_limits = BlurtLimits(each_reader=1, checks_each_reader=3)
    checked(0, 0.9, 0, 0)
    assert error(send(hana)) == (422, "blurt_rude")
    assert error(send(hana)) == (422, "blurt_rude")
    asked = checked(*SAFE)
    post(hana)

    assert error(send(hana)) == (429, "daily_limit")
    assert len(asked) == 1


def test_trying_again_and_again_ends_too(hana: Person) -> None:
    app.state.blurt_limits = BlurtLimits(checks_each_reader=2)
    asked = checked(0, 0.9, 0, 0)

    answers = [error(send(hana)) for _ in range(3)]

    assert answers == [(422, "blurt_rude")] * 2 + [(429, "daily_limit")]
    assert len(asked) == 2


def test_a_check_that_cost_nothing_does_not_count(hana: Person) -> None:
    app.state.blurt_limits = BlurtLimits(checks_everyone=1)
    app.state.sarvam = Sarvam(
        "key", transport=httpx2.MockTransport(lambda _: httpx2.Response(503, json={}))
    )
    for _ in range(3):
        assert error(send(hana)) == (503, "sarvam_unavailable")
    checked(*SAFE)

    post(hana)


@pytest.mark.parametrize("which", ["checks_each_address", "checks_everyone"])
def test_the_limits_for_an_address_and_for_everyone(hana: Person, asha: Person, which: str) -> None:
    app.state.blurt_limits = BlurtLimits(**{which: 1})
    asked = checked(*SAFE)
    post(hana)

    assert error(send(asha)) == (429, "daily_limit")
    assert len(asked) == 1


def test_a_new_day_starts_from_zero(hana: Person, monkeypatch: pytest.MonkeyPatch) -> None:
    app.state.blurt_limits = BlurtLimits(each_reader=1)
    checked(*SAFE)
    post(hana)
    tomorrow = limits.today() + timedelta(days=1)
    monkeypatch.setattr(limits, "today", lambda: tomorrow)

    post(hana)


# Reports and hiding


def report(person: Person, blurt: Any, reason: str = "rude") -> httpx2.Response:
    return person.ask("POST", f"/blurts/{blurt['id']}/reports", reason=reason)


def test_someone_who_reports_one_does_not_see_it_again(hana: Person, asha: Person) -> None:
    kept, wrong = post(hana, "kept"), post(hana, "wrong")

    assert report(asha, wrong).status_code == 204
    # A weak connection can send it twice
    assert report(asha, wrong).status_code == 204

    assert texts(asha) == ["kept"]
    assert texts(hana) == ["wrong", "kept"]
    assert len(run("SELECT 1 FROM blurt_reports")) == 1
    older = asha.ask("GET", f"/blurts?before={wrong['id']}").json()
    assert [one["id"] for one in older["blurts"]] == [kept["id"]]


def test_three_reports_hide_it_for_everyone(client: TestClient, hana: Person) -> None:
    blurt = post(hana)
    before = look(hana)
    people = [new_person(client, "") for _ in range(4)]

    for person in people[:2]:
        report(person, blurt)
        report(person, blurt)
    assert texts(hana) == ["I cried."]
    report(people[2], blurt)

    assert texts(hana) == texts(people[3]) == []
    assert look(hana, before["newest"])["gone"] == [blurt["id"]]
    assert error(report(people[3], blurt)) == (404, "not_found")
    assert run("SELECT status FROM blurts")[0].status == "hidden"


def test_what_cannot_be_reported(hana: Person, asha: Person) -> None:
    blurt = post(hana)

    assert error(report(hana, blurt)) == (422, "invalid_input")
    assert error(report(asha, blurt, reason="boring")) == (422, "invalid_input")
    assert error(report(asha, {"id": str(uuid4())})) == (404, "not_found")
    assert run("SELECT 1 FROM blurt_reports") == []


def test_one_address_cannot_empty_the_window(hana: Person, asha: Person) -> None:
    app.state.blurt_limits = BlurtLimits(reports_each_address=1)
    one, two = post(hana, "one"), post(hana, "two")
    report(asha, one)

    assert error(report(asha, two)) == (429, "daily_limit")
    assert texts(asha) == ["two"]


def test_hiding_a_person_works_now_and_later(hana: Person, asha: Person) -> None:
    mine = post(asha, "mine")
    first, second = post(hana, "first"), post(hana, "second")
    before = look(asha)

    response = asha.ask("POST", f"/blurts/{first['id']}/hide-person")

    assert response.status_code == 200
    assert set(response.json()["gone"]) == {first["id"], second["id"]}
    post(hana, "later")
    assert texts(asha) == ["mine"]
    assert look(asha, before["newest"])["blurts"] == []
    # Hana sees everything, and cannot know
    assert texts(hana) == ["later", "second", "first", "mine"]
    assert error(asha.ask("POST", f"/blurts/{mine['id']}/hide-person")) == (422, "invalid_input")
    gone = asha.ask("POST", f"/blurts/{uuid4()}/hide-person")
    assert error(gone) == (404, "not_found")


def test_reports_and_hidden_people_stay_after_a_new_start(hana: Person, asha: Person) -> None:
    reported = post(hana, "reported")
    report(asha, reported)
    third = new_person(hana.client, "")
    hidden = post(third, "of a hidden person")
    asha.ask("POST", f"/blurts/{hidden['id']}/hide-person")
    post(hana, "fine")

    # As after a new start of the backend
    app.state.window = Window(app.state.sessions)

    assert texts(asha) == ["fine"]


# What we do with reports


def look_at(monkeypatch: pytest.MonkeyPatch, *answers: str) -> None:
    left = iter(answers)

    def answer(_: str) -> str:
        try:
            return next(left)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", answer)

    async def run_it() -> None:
        engine = create_async_engine(load_settings().sqlalchemy_url, poolclass=NullPool)
        await look_at_reports.look(create_sessions(engine))
        await engine.dispose()

    asyncio.run(run_it())


def test_we_remove_one_and_keep_another(
    client: TestClient,
    hana: Person,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    people = [new_person(client, "") for _ in range(4)]
    post(hana, "never reported")
    later, bad, fine = (post(hana, text) for text in ("decide later", "bad", "fine"))
    report(people[0], later, "other")
    for person in people[:3]:
        report(person, bad)
        report(person, fine, "spoiler")
    before = look(hana)

    look_at(monkeypatch, "r", "k", "")

    printed = capsys.readouterr().out
    assert "3 to look at" in printed
    assert "1. HIDDEN. Reported as: 3 rude" in printed
    assert "2. HIDDEN. Reported as: 3 spoiler" in printed
    assert "3. Still shown. Reported as: 1 other" in printed
    assert "never reported" not in printed
    assert hana.id not in printed
    # The backend sees it without a new start
    after = look(hana, before["newest"])
    assert ([one["text"] for one in after["blurts"]], after["gone"]) == (["fine"], [])
    assert texts(hana) == ["fine", "decide later", "never reported"]
    # Those who reported it still do not see it, and nobody can hide it again
    assert texts(people[0]) == ["never reported"]
    assert report(people[3], fine).status_code == 204
    assert "fine" in texts(hana)
    look_at(monkeypatch)
    assert "1 to look at" in capsys.readouterr().out


def test_nothing_to_look_at(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    look_at(monkeypatch)

    assert "No reports" in capsys.readouterr().out


def test_words_and_people_are_never_in_a_log(
    hana: Person, asha: Person, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level("INFO"):
        report(asha, post(hana, "A very own thought."))
        send(hana, "You are stupid")

    rows = str(run("SELECT * FROM requests")) + str(run("SELECT * FROM sarvam_calls"))
    for place in (caplog.text, rows):
        assert "very own" not in place
        assert "stupid" not in place


def test_the_samples_run(capsys: pytest.CaptureFixture[str]) -> None:
    """With the fake, so this says nothing about how good the questions are."""
    asyncio.run(blurt_samples.main())

    printed = capsys.readouterr().out
    assert all(sample.text in printed for sample in blurt_samples.SAMPLES)
    assert "Too strict with 0 of" in printed
    assert "fake Sarvam" in printed
