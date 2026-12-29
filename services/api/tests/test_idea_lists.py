"""Lists of ideas that write themselves, for books that we have no list for."""

import asyncio
import json
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient

from app import look_at_ideas
from app.clients import wikipedia
from app.clients.fake_sarvam import PAGE, create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.clients.wikipedia import Wikipedia, WikipediaFailed
from app.core.settings import load_settings
from app.main import app
from app.repositories.database import create_engine, create_sessions
from app.services.idea_lists import IdeaWriter
from tests.people import Person, new_person, run
from tests.test_checks import check, picture, send

pytestmark = pytest.mark.usefixtures("tables")

WORK = "/works/OL1W"
BOOK = {"title": "Learning Well", "author": "Asha Rao", "catalogue_id": WORK}
TEXT = """Learning Well is a book by Asha Rao about how people learn.

== Summary ==
Rao says that you should do a little each day.

=== Rest ===
She also writes about sleep.

== Reception ==
Critics said that the studies in it are weak.

=== Praise ===
One newspaper loved it.

== References ==
"""


class Pages:
    """A Wikipedia that remembers what it was asked."""

    def __init__(self, title: str = "Learning Well (book)", text: str = TEXT) -> None:
        self.asked: list[str] = []
        self._title = title
        self._text = text
        self.client = Wikipedia(httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        self.asked.append(str(request.url))
        page = {"title": self._title, "index": 1}
        if "titles" in request.url.params:
            page = {"title": self._title, "extract": self._text}
        return httpx2.Response(200, json={"query": {"pages": [page]}})


class Paid:
    """A Sarvam that costs credits. Remembers what it was sent."""

    def __init__(self, kind: str = "teaches", ideas: list[str] = PAGE, sure: float = 0.95) -> None:
        self.sent: list[str] = []
        self._kind, self._ideas, self._sure = kind, ideas, sure
        self.client = Sarvam("key", transport=httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        self.sent.append(request.content.decode())
        body = json.loads(request.content)
        if request.url.path == "/v2/systemone":
            answers = {number: {"noul": self._sure} for number in body["questions"]}
            return httpx2.Response(200, json={"answers": answers, "usage": {"input_tokens": 9}})
        message = {"content": json.dumps({"kind": self._kind, "ideas": self._ideas})}
        return httpx2.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": message}],
                "usage": {"prompt_tokens": 9, "completion_tokens": 9},
            },
        )


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(wikipedia, "SECONDS_BETWEEN", 0)
    run("DELETE FROM book_ideas")
    run("DELETE FROM photo_use")
    run(
        "INSERT INTO catalogue (catalogue_id, title, other_titles, author, readers, editions,"
        " title_words, words) VALUES (:id, 'Learning Well', '{}', 'Asha Rao', 99, 1, '{}', '')"
        " ON CONFLICT DO NOTHING",
        id=WORK,
    )
    with TestClient(app) as test_client:
        yield test_client
    run("DELETE FROM book_ideas")
    run("DELETE FROM catalogue WHERE catalogue_id = :id", id=WORK)


@pytest.fixture
def hana(client: TestClient) -> Person:
    app.state.sarvam = create_fake_sarvam()
    return new_person(client, "Hana")


def writes_with(pages: Pages, paid: Paid, each_day: int = 20) -> IdeaWriter:
    writer = IdeaWriter(paid.client, pages.client, app.state.sessions, each_day=each_day)
    app.state.idea_writer = writer
    return writer


def finish(client: TestClient) -> None:
    assert client.portal
    client.portal.call(app.state.idea_writer.finish)


def shelf(hana: Person, words: str = "They moved to the city.", **book: Any) -> str:
    book_id: str = hana.ask("POST", "/books", **(BOOK | book)).json()["id"]
    response = hana.client.post(
        f"/v1/books/{book_id}/entries",
        headers=hana.headers,
        data={"text": words, "client_id": str(uuid4())},
    )
    assert response.status_code == 201
    return book_id


def saved() -> list[Any]:
    return [row.ideas for row in run("SELECT ideas FROM book_ideas")]


def test_after_a_question_we_know_the_book_next_time(client: TestClient, hana: Person) -> None:
    writes_with(Pages(), Paid())
    book = shelf(hana, PAGE[1])

    assert check(hana, book).json()["kind"] == "question"
    finish(client)

    assert saved() == [[idea.rstrip(".") for idea in PAGE]]
    found = check(hana, book).json()
    assert (found["kind"], found["got"]) == ("ideas", [PAGE[1].rstrip(".")])
    # We do not know where in the book these are
    assert found["also"] == []


def test_a_finished_book_gets_new_ideas_too(client: TestClient, hana: Person) -> None:
    writes_with(Pages(), Paid())
    book = shelf(hana, f"I finished the book. {PAGE[1]}")
    check(hana, book)
    finish(client)

    assert check(hana, book).json()["also"] == [PAGE[2].rstrip(".")]


def test_after_a_photo_too(client: TestClient, hana: Person) -> None:
    pages = Pages()
    writes_with(pages, Paid())
    book = shelf(hana)

    assert send(hana, book, picture()).status_code == 200
    finish(client)

    assert len(saved()) == 1


def test_it_sends_only_the_book(client: TestClient, hana: Person) -> None:
    pages, paid = Pages(), Paid()
    writes_with(pages, paid)
    book = shelf(hana, "My secret thought about zebras.", title="My private title")
    check(hana, book)
    finish(client)

    everything = " ".join([*pages.asked, *paid.sent])
    assert "Learning" in everything
    for private in ("zebras", "private", "Hana", hana.id, book):
        assert private not in everything


def test_sarvam_never_sees_what_critics_say(client: TestClient, hana: Person) -> None:
    """It took their doubts for ideas of the book."""
    paid = Paid()
    writes_with(Pages(), paid)
    check(hana, shelf(hana))
    finish(client)

    assert len(paid.sent) == 2
    for sent in paid.sent:
        assert "a little each day" in sent and "about sleep" in sent
        assert "studies in it are weak" not in sent and "newspaper" not in sent


@pytest.mark.parametrize(
    ("pages", "paid"),
    [
        # Another book, or a page that does not name the author
        (Pages(title="Learning Badly"), Paid()),
        (Pages(text="Learning Well is a film."), Paid()),
        # A novel, or a topic where a wrong idea could hurt
        (Pages(), Paid(kind="story", ideas=[])),
        (Pages(), Paid(kind="careful")),
        # The page does not say it
        (Pages(), Paid(sure=0.7)),
        # Too few to compare with
        (Pages(), Paid(ideas=PAGE[:2])),
        # Copied from the page, or not an idea
        (Pages(), Paid(ideas=[*PAGE[:2], "You should do a little each day"])),
        (Pages(), Paid(ideas=[*PAGE[:2], "The book talks about how people learn"])),
    ],
)
def test_rather_no_list_than_a_wrong_one(
    client: TestClient, hana: Person, pages: Pages, paid: Paid
) -> None:
    writes_with(pages, paid)
    book = shelf(hana)
    check(hana, book)
    finish(client)

    assert saved() == [[]]
    assert check(hana, book).json()["kind"] == "question"


def test_each_book_is_paid_for_once(client: TestClient, hana: Person) -> None:
    pages, paid = Pages(), Paid(kind="story", ideas=[])
    writes_with(pages, paid)
    book = shelf(hana)
    check(hana, book)
    finish(client)
    before = len(paid.sent)
    # As after a restart
    writes_with(pages, paid)
    check(hana, book)
    finish(client)

    assert before == len(paid.sent) == 1


@pytest.mark.parametrize("each_day", [0, 1])
def test_a_day_has_a_limit(client: TestClient, hana: Person, each_day: int) -> None:
    run("INSERT INTO book_ideas (catalogue_id, ideas) VALUES ('/works/OL2W', '[]')")
    paid = Paid()
    writes_with(Pages(), paid, each_day)
    check(hana, shelf(hana))
    finish(client)

    assert paid.sent == []


@pytest.mark.parametrize("catalogue_id", [None, "/works/OL404W"])
def test_a_title_of_their_own_stays_here(
    client: TestClient, hana: Person, catalogue_id: str | None
) -> None:
    pages = Pages()
    writes_with(pages, Paid())
    check(hana, shelf(hana, title="My diary", catalogue_id=catalogue_id))
    finish(client)

    assert pages.asked == []


def test_a_problem_never_reaches_the_reader(client: TestClient, hana: Person) -> None:
    def down(_: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("down")

    paid = Paid()
    pages = Wikipedia(httpx2.MockTransport(down))
    app.state.idea_writer = IdeaWriter(paid.client, pages, app.state.sessions, each_day=20)

    assert check(hana, shelf(hana)).json()["kind"] == "question"
    finish(client)

    # Not saved, so it can try again another day
    assert saved() == []


def test_a_broken_answer_is_not_saved_as_no_ideas(client: TestClient, hana: Person) -> None:
    writes_with(Pages(), Paid(kind="something else"))
    check(hana, shelf(hana))
    finish(client)

    assert saved() == []


def test_it_waits_when_wikipedia_asks_for_it() -> None:
    asked = []

    def busy(request: httpx2.Request) -> httpx2.Response:
        asked.append(request)
        return httpx2.Response(429, headers={"retry-after": "1000"})

    async def ask_twice() -> None:
        pages = Wikipedia(httpx2.MockTransport(busy))
        for _ in range(2):
            with pytest.raises(WikipediaFailed):
                await pages.find_titles("Learning Well")
        await pages.close()

    asyncio.run(ask_twice())

    assert len(asked) == 1


def test_the_dashboard_counts_what_it_cost(client: TestClient, hana: Person) -> None:
    run("DELETE FROM sarvam_calls WHERE job = 'ideas'")
    writes_with(Pages(), Paid())
    check(hana, shelf(hana))
    finish(client)

    rows = run("SELECT reader_id FROM sarvam_calls WHERE job = 'ideas'")
    assert [row.reader_id for row in rows] == [None, None]


@pytest.mark.parametrize(("answer", "left"), [("r", 0), ("", 3)])
def test_we_can_look_and_remove_one(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    answer: str,
    left: int,
) -> None:
    run(
        "INSERT INTO book_ideas (catalogue_id, page, ideas) VALUES (:id, 'A page', :ideas)",
        id=WORK,
        ideas=json.dumps(PAGE),
    )
    monkeypatch.setattr("builtins.input", lambda _: answer)

    async def look() -> None:
        engine = create_engine(load_settings().sqlalchemy_url)
        await look_at_ideas.look(create_sessions(engine))
        await engine.dispose()

    asyncio.run(look())

    assert "Learning Well" in capsys.readouterr().out
    assert [len(ideas) for ideas in saved()] == [left]
