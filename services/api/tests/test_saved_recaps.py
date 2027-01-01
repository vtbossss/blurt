"""From a journal to a recap someone can play, through the real endpoints."""

import asyncio
import json
from base64 import b64encode
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import sleep
from typing import Any
from uuid import UUID, uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text

from app import reset_limits
from app.clients import fake_sarvam, sarvam
from app.clients.sarvam import Sarvam
from app.core.settings import load_settings
from app.main import app
from app.repositories import daily_use, database
from app.services import limits, saved_recaps, usage

pytestmark = pytest.mark.usefixtures("tables")

SOUND = (Path(fake_sarvam.__file__).parent / "fake_voice.mp3").read_bytes()


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def chat(answer: object) -> httpx2.Response:
    message = {"content": json.dumps(answer)}
    return httpx2.Response(
        200,
        json={
            "choices": [{"finish_reason": "stop", "message": message}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 50},
        },
    )


class FakeSarvam:
    """Counts as the real one, so the limits do too. Set `voice` to make speaking fail."""

    def __init__(self) -> None:
        self.jobs: list[str] = []
        self.spoken: list[dict[str, Any]] = []
        self.voice = httpx2.Response(200, json={"audios": [b64encode(SOUND).decode()]})
        self.slow = 0.0
        # Runs just before we answer with the sound
        self.meanwhile: Callable[[], object] = lambda: None
        maker = app.state.recap_maker
        client = Sarvam("key", transport=httpx2.MockTransport(self._answer))
        object.__setattr__(maker, "sarvam", client)

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if request.url.path == "/text-to-speech":
            self.jobs.append("voice")
            self.spoken.append(body)
            sleep(self.slow)
            self.meanwhile()
            return self.voice
        wanted = body["response_format"]["json_schema"]
        self.jobs.append(wanted["name"])
        if wanted["name"] == "takeaways":
            return chat({"mood": "calm", "notes": []})
        if wanted["name"] == "script":
            return chat({"texts_in_roman_script": ["Pichli baar, aapko darr laga."]})
        told = {name: "you were scared." for name in wanted["schema"]["properties"]}
        # Each part is about something else
        other = [name for name in told if name.startswith("note_2")]
        return chat(told | dict.fromkeys(other, "it ended well."))


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    monkeypatch.setenv("DAILY_RECAPS_PER_READER", "2")
    monkeypatch.setenv("DAILY_RECAPS", "3")
    run("DELETE FROM recap_use")
    with TestClient(app) as test_client:
        test_client.headers.update(new_reader(test_client))
        yield test_client
    run("DELETE FROM recap_use")


@pytest.fixture
def fake(client: TestClient) -> FakeSarvam:
    return FakeSarvam()


def new_reader(client: TestClient) -> dict[str, str]:
    return {"Authorization": f"Bearer {client.post('/v1/readers').json()['token']}"}


@pytest.fixture
def book(client: TestClient) -> str:
    return add_book(client)


def add_book(client: TestClient, title: str = "Godan") -> str:
    book_id: str = client.post("/v1/books", json={"title": title, "author": "P"}).json()["id"]
    return book_id


def say(
    book: str,
    *takeaways: str,
    language: str | None = "en-IN",
    hours_ago: float = 0,
    new_session: bool = False,
) -> str:
    """Save an entry straight away, without a recording."""
    entry_id = str(uuid4())
    run(
        "INSERT INTO entries (id, book_id, client_id, chapter, language, transcript,"
        " transcript_shown, takeaways, mood, new_session, created_at)"
        " VALUES (:id, :book, :client, '4', :language, 'words', 'words',"
        " CAST(:takeaways AS jsonb), 'tense', :new_session,"
        " clock_timestamp() - :ago * interval '1 hour')",
        ago=hours_ago,
        new_session=new_session,
        id=entry_id,
        client=entry_id,
        book=book,
        language=language,
        takeaways=json.dumps(takeaways),
    )
    return entry_id


def open_recap(client: TestClient, book: str, scope: str = "recent") -> httpx2.Response:
    response: httpx2.Response = client.post(f"/v1/books/{book}/recaps", json={"scope": scope})
    return response


def error(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def used() -> dict[str, float]:
    return {row.who: row.recaps for row in run("SELECT * FROM recap_use")}


def test_a_recap_can_be_opened_and_played(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "It scared me.")

    response = open_recap(client, book)

    recap = response.json()
    assert response.status_code == 201
    assert recap == {
        "id": recap["id"],
        "book_id": book,
        "scope": "recent",
        "language": "en-IN",
        "text_shown": "Last time, in chapter 4, you were scared.",
        "seconds": pytest.approx(8, abs=0.2),
        "audio_url": f"/v1/recaps/{recap['id']}/audio",
    }
    played = client.get(recap["audio_url"])
    assert played.status_code == 200
    assert played.content == SOUND
    assert played.headers["content-type"] == "audio/mpeg"
    # Private, so nothing between us and the reader may keep it
    assert "private" in played.headers["cache-control"]
    assert fake.spoken[0]["text"] == recap["text_shown"]
    # The entry was tense, so the voice is livelier
    assert fake.spoken[0]["pace"] == 1.02


def test_replaying_is_free(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book)

    again = open_recap(client, book)

    assert again.status_code == 200
    assert again.json() == first.json()
    assert fake.jobs == ["recap", "voice"]
    assert set(used().values()) == {1}


def test_something_new_gives_a_new_recap(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book).json()
    say(book, "Then I laughed.")

    second = open_recap(client, book)

    assert second.status_code == 201
    assert second.json()["id"] != first["id"]
    # Only the newest one is kept
    assert error(client.get(first["audio_url"])) == (404, "not_found")
    assert len(run("SELECT id FROM recaps WHERE book_id = :book", book=book)) == 1


@pytest.mark.parametrize("change", ["correct", "delete"])
def test_changing_an_entry_deletes_the_recap(
    client: TestClient, fake: FakeSarvam, book: str, change: str
) -> None:
    say(book, "It scared me.")
    entry = say(book, "I hated him.")
    recap = open_recap(client, book).json()

    if change == "correct":
        client.patch(f"/v1/entries/{entry}", json={"takeaways": ["I liked him."]})
    else:
        client.delete(f"/v1/entries/{entry}")

    # At once, not when the next one is made: its words are still in the sound
    assert run("SELECT id FROM recaps WHERE book_id = :book", book=book) == []
    assert error(client.get(recap["audio_url"])) == (404, "not_found")
    assert open_recap(client, book).status_code == 201


def test_an_entry_deleted_meanwhile_is_never_saved_in_a_recap(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It scared me.")
    entry = say(book, "A secret.")
    fake.meanwhile = lambda: run("DELETE FROM entries WHERE id = :id", id=entry)

    response = open_recap(client, book)

    assert error(response) == (503, "sarvam_unavailable")
    assert response.json()["error"]["retry"] is True
    assert run("SELECT id FROM recaps WHERE book_id = :book", book=book) == []


def test_asking_twice_at_once_makes_one(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "It scared me.")
    fake.slow = 0.3

    with ThreadPoolExecutor() as pool:
        answers = list(pool.map(lambda _: open_recap(client, book), range(3)))

    assert sorted(answer.status_code for answer in answers) == [200, 200, 201]
    assert len({answer.json()["id"] for answer in answers}) == 1
    assert fake.jobs == ["recap", "voice"]


def test_the_language_is_the_one_they_spoke_last_or_chose(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "One", language="ta-IN")
    say(book, "Two", language="hi-IN")
    say(book, "Three", language=None)
    assert open_recap(client, book).json()["language"] == "hi-IN"

    client.patch("/v1/me", json={"language": "ml-IN"})

    # In another language it is another recap
    assert open_recap(client, book).json()["language"] == "ml-IN"
    assert [spoken["language_code"] for spoken in fake.spoken] == ["hi-IN", "ml-IN"]


def test_english_letters_are_only_shown(client: TestClient, fake: FakeSarvam, book: str) -> None:
    client.patch("/v1/me", json={"script": "latin"})
    say(book, "डर लगा", language="hi-IN")

    recap = open_recap(client, book).json()

    assert recap["text_shown"] == "Pichli baar, aapko darr laga."
    assert fake.spoken[0]["text"].startswith("पिछली बार")
    assert "text_spoken" not in recap


@pytest.mark.parametrize("language", ["ur-IN", None])
def test_a_language_we_cannot_speak(
    client: TestClient, fake: FakeSarvam, book: str, language: str | None
) -> None:
    say(book, "One", language=language)

    assert error(open_recap(client, book)) == (422, "language_not_supported")
    assert fake.jobs == []


def test_a_book_with_no_entries_has_no_recap(client: TestClient, book: str) -> None:
    assert error(open_recap(client, book)) == (422, "nothing_to_recap")


def test_nothing_about_the_book_is_looked_at_only_once(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book)

    for _ in range(2):
        assert error(open_recap(client, book)) == (422, "nothing_to_recap")

    assert fake.jobs == ["takeaways"]
    assert set(used().values()) == {0}


def test_a_reader_has_a_daily_limit(client: TestClient, fake: FakeSarvam) -> None:
    books = [add_book(client, title) for title in ("One", "Two", "Three")]
    for book in books:
        say(book, "It scared me.")

    answers = [open_recap(client, book) for book in books]

    assert [answer.status_code for answer in answers[:2]] == [201, 201]
    assert error(answers[2]) == (429, "daily_limit")
    assert "tomorrow" in answers[2].json()["error"]["message"]
    assert fake.jobs.count("voice") == 2
    assert limits.EVERYONE in used()


def test_everyone_together_has_a_daily_limit(client: TestClient, fake: FakeSarvam) -> None:
    run("INSERT INTO recap_use VALUES (:day, 'everyone', 3)", day=limits.today())
    book = add_book(client)
    say(book, "It scared me.")

    assert error(open_recap(client, book)) == (429, "daily_limit")
    assert fake.jobs == []
    # The reader's own count is not touched
    assert used() == {"everyone": 3}


def test_one_address_cannot_use_up_every_recap(client: TestClient, fake: FakeSarvam) -> None:
    app.state.recap_maker.limits.__dict__.update(each_reader=1, each_address=2, everyone=10)
    answers = []
    for _ in range(3):
        client.headers.update(new_reader(client))
        book = add_book(client)
        say(book, "It scared me.")
        answers.append(open_recap(client, book))

    assert [answer.status_code for answer in answers] == [201, 201, 429]
    assert "Your internet connection" in answers[2].json()["error"]["message"]
    # The one we refused counts for nobody
    assert used()["everyone"] == 2

    # `make server-reset-limits` helps here too
    asyncio.run(daily_reset())
    assert open_recap(client, book).status_code == 201


async def daily_reset() -> None:
    engine = database.create_engine(load_settings().sqlalchemy_url)
    await daily_use.reset(database.create_sessions(engine), limits.today())
    await engine.dispose()


def test_at_the_limit_the_last_recap_plays(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "One")
    open_recap(client, book)
    say(book, "Two")
    last = open_recap(client, book).json()
    say(book, "Three")

    response = open_recap(client, book)

    assert response.status_code == 200
    assert response.json() == last
    assert client.get(last["audio_url"]).content == SOUND


def test_if_sarvam_is_down_the_last_recap_plays(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "One")
    last = open_recap(client, book).json()
    say(book, "Two")
    fake.voice = httpx2.Response(402)

    response = open_recap(client, book)

    assert (response.status_code, response.json()) == (200, last)
    # Sarvam did not speak, so it is given back
    assert set(used().values()) == {1}


def test_a_failed_recap_can_be_tried_again(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "One")
    working, fake.voice = fake.voice, httpx2.Response(503)
    assert error(open_recap(client, book)) == (503, "sarvam_unavailable")
    fake.voice = working

    assert open_recap(client, book).status_code == 201
    assert set(used().values()) == {1}


def test_others_cannot_open_or_play_it(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "It scared me.")
    recap = open_recap(client, book).json()
    other = new_reader(client)

    for response in (
        client.post(f"/v1/books/{book}/recaps", headers=other, json={}),
        client.get(recap["audio_url"], headers=other),
        client.get(f"/v1/recaps/{uuid4()}/audio"),
    ):
        assert error(response) == (404, "not_found")
    client.headers.pop("Authorization")
    assert error(client.get(recap["audio_url"])) == (401, "unauthorized")
    assert error(open_recap(client, book)) == (401, "unauthorized")


def test_after_a_new_journal_last_time_is_only_that_one(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It was slow.", hours_ago=0.5)
    first = say(book, "He lied.", hours_ago=0.2, new_session=True)
    say(book, "It scared me.", "She left.", hours_ago=0.1)

    recent = open_recap(client, book).json()["text_shown"]
    whole = open_recap(client, book, "whole_book").json()["text_shown"]

    assert "slow" not in recent
    assert recent.startswith("Last time, ")
    assert whole == "At first, in chapter 4, it was slow. Then, he lied. It scared you. She left."

    # The rest of that session must not move into the one before it
    client.delete(f"/v1/entries/{first}")
    run("DELETE FROM recap_use")

    assert "slow" not in open_recap(client, book).json()["text_shown"]


def test_the_whole_book_is_another_recap(client: TestClient, fake: FakeSarvam, book: str) -> None:
    say(book, "It was slow.", hours_ago=50)
    say(book, "It scared me.")
    recent = open_recap(client, book).json()

    whole = open_recap(client, book, "whole_book")

    assert whole.status_code == 201
    assert whole.json()["scope"] == "whole_book"
    assert whole.json()["text_shown"] == (
        "At first, in chapter 4, it was slow. Then, it scared you."
    )
    # Both sentences, with a breath in between
    assert whole.json()["seconds"] > 2 * recent["seconds"]
    assert client.get(whole.json()["audio_url"]).content != SOUND
    # Both are kept, and both are free from now on
    assert open_recap(client, book).json() == recent
    assert open_recap(client, book, "whole_book").status_code == 200
    assert fake.jobs == ["recap", "voice", "voice", "voice"]
    # It counts as one of today's
    assert set(used().values()) == {2}


def test_after_one_sitting_the_whole_book_still_starts_at_the_beginning(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    """The recap of the last time has room for only the newest notes."""
    say(book, "It was slow.", hours_ago=1)
    say(book, "It scared me.")
    recent = open_recap(client, book).json()

    whole = open_recap(client, book, "whole_book")

    assert whole.status_code == 201
    assert whole.json()["text_shown"] == (
        "At first, in chapter 4, it was slow. Then, it scared you."
    )
    assert recent["text_shown"].startswith("Last time, ")
    assert open_recap(client, book, "whole_book").json() == whole.json()
    # Their own words were right already, so only the voice costs something
    assert fake.jobs == ["recap", "voice", "voice", "voice"]


def test_after_one_entry_the_whole_book_is_the_same_recap_and_free(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It scared me.")

    whole = open_recap(client, book, "whole_book")
    recent = open_recap(client, book)

    assert (whole.status_code, recent.status_code) == (201, 200)
    assert whole.json()["text_shown"] == recent.json()["text_shown"]
    assert whole.json()["id"] != recent.json()["id"]
    assert client.get(whole.json()["audio_url"]).content == SOUND
    assert fake.jobs == ["recap", "voice"]


def open_session(client: TestClient, book: str, entry: str) -> httpx2.Response:
    wanted = {"scope": "session", "entry_id": entry}
    response: httpx2.Response = client.post(f"/v1/books/{book}/recaps", json=wanted)
    return response


def test_an_old_session_has_a_recap_of_its_own(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    first = say(book, "It was slow.", hours_ago=50)
    last = say(book, "He lied.", hours_ago=49)
    say(book, "She left.", hours_ago=0.2)
    recent = open_recap(client, book).json()

    recap = open_session(client, book, first)

    assert recap.status_code == 201
    assert recap.json()["scope"] == "session"
    # Not "last time", because that was another one
    assert recap.json()["text_shown"] == "That time, in chapter 4, it was slow. Then, he lied."
    # Any entry of that session gives the same one, and it is free from now on
    again = open_session(client, book, last)
    assert (again.status_code, again.json()) == (200, recap.json())
    assert open_recap(client, book).json() == recent


def test_each_session_keeps_its_recap_when_they_say_more(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    one = say(book, "It was slow.", hours_ago=50)
    two = say(book, "He lied.", hours_ago=20)
    say(book, "She left.", hours_ago=0.3)
    first, second = open_session(client, book, one), open_session(client, book, two)
    run("DELETE FROM recap_use")

    say(book, "It scared me.", new_session=True)

    assert first.json()["text_shown"] != second.json()["text_shown"]
    for entry, recap in ((one, first), (two, second)):
        again = open_session(client, book, entry)
        assert (again.status_code, again.json()) == (200, recap.json())
    assert used() == {}


def test_a_long_session_is_told_from_its_start(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    """The recap of the last time has room for only the newest notes."""
    say(book, "It was slow.", hours_ago=50)
    first = say(book, "He lied.", hours_ago=1, new_session=True)
    for note in ("She left.", "It rained.", "They met.", "He ran.", "She sang.", "It ended."):
        say(book, note, hours_ago=0.5)

    told = open_session(client, book, first).json()["text_shown"]

    assert told.startswith("That time, in chapter 4, he lied. Then, she left.")
    assert told.endswith("it ended.")
    assert "slow" not in told


def test_after_new_journal_it_is_only_that_one(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    before = say(book, "It was slow.", hours_ago=0.5)
    say(book, "He lied.", hours_ago=0.2, new_session=True)

    told = open_session(client, book, before).json()["text_shown"]

    assert told == "That time, in chapter 4, it was slow."


def test_a_session_that_another_recap_tells_already_is_free(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    entry = say(book, "It was slow.", hours_ago=50)
    whole = open_recap(client, book, "whole_book").json()
    # The only session is the whole book
    assert open_session(client, book, entry).json() == whole

    newest = say(book, "It scared me.")
    recent = open_recap(client, book).json()
    spoken = len(fake.spoken)
    # They said only one thing last time
    again = open_session(client, book, newest)
    assert (again.status_code, again.json()) == (200, recent)
    assert len(fake.spoken) == spoken


def test_a_session_never_plays_the_recap_of_another_one(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It was slow.", hours_ago=50)
    say(book, "He lied.", hours_ago=20)
    recent = open_recap(client, book).json()
    newest = say(book, "It scared me.")
    fake.voice = httpx2.Response(500)
    run("DELETE FROM recap_use")

    # For "where you left off", the last one is better than silence
    assert open_recap(client, book).json() == recent
    run("DELETE FROM recap_use")
    assert error(open_session(client, book, newest)) == (503, "sarvam_unavailable")


def test_another_voice_speaks_only_that_session_again(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    one = say(book, "It was slow.", hours_ago=50)
    two = say(book, "He lied.", hours_ago=20)
    say(book, "She left.")
    first, second = open_session(client, book, one).json(), open_session(client, book, two).json()
    run("DELETE FROM recap_use")
    client.patch("/v1/me", json={"voice": "man"})

    again = open_session(client, book, one)

    assert again.status_code == 201
    assert again.json()["text_shown"] == first["text_shown"]
    assert error(client.get(first["audio_url"])) == (404, "not_found")
    assert client.get(second["audio_url"]).status_code == 200


def test_deleting_an_entry_deletes_the_recaps_of_sessions(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    entry = say(book, "A secret.", hours_ago=50)
    say(book, "She left.")
    recap = open_session(client, book, entry).json()

    client.delete(f"/v1/entries/{entry}")

    assert error(client.get(recap["audio_url"])) == (404, "not_found")
    assert error(open_session(client, book, entry)) == (404, "not_found")


def test_a_session_with_nothing_about_the_book(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    entry = say(book, hours_ago=50)
    say(book, "She left.")

    assert error(open_session(client, book, entry)) == (422, "nothing_to_recap")
    assert fake.jobs == []


def test_a_session_is_only_found_in_their_own_book(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    entry = say(book, "A secret.", hours_ago=50)
    other = add_book(client, "Emma")
    say(other, "She left.")

    assert error(open_session(client, other, entry)) == (404, "not_found")
    assert error(open_session(client, other, str(uuid4()))) == (404, "not_found")
    client.headers.update(new_reader(client))
    assert error(open_session(client, book, entry)) == (404, "not_found")


@pytest.mark.parametrize(
    "wanted",
    [{"scope": "session"}, {"scope": "recent", "entry_id": str(uuid4())}, {"entry_id": "x"}],
)
def test_the_session_must_be_named_and_only_then(
    client: TestClient, book: str, wanted: dict[str, str]
) -> None:
    response = client.post(f"/v1/books/{book}/recaps", json=wanted)
    assert error(response) == (422, "invalid_input")


def test_deleting_an_entry_deletes_both_recaps(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It was slow.", hours_ago=50)
    entry = say(book, "It scared me.")
    addresses = [open_recap(client, book, s).json()["audio_url"] for s in ("recent", "whole_book")]

    client.delete(f"/v1/entries/{entry}")

    for address in addresses:
        assert error(client.get(address)) == (404, "not_found")


def test_a_book_without_takeaways_has_no_whole_book_recap(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, hours_ago=50)
    say(book)

    assert error(open_recap(client, book, "whole_book")) == (422, "nothing_to_recap")
    # Looking for missing takeaways in a whole book could cost a lot
    assert fake.jobs == []


def test_we_hear_about_recaps_that_are_far_too_long(
    client: TestClient,
    fake: FakeSarvam,
    book: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    say(book, "A secret.")
    monkeypatch.setitem(saved_recaps.SECONDS, "recent", 5)

    # It still plays, and is not paid for twice
    assert open_recap(client, book).status_code == 201
    assert fake.jobs == ["recap", "voice"]
    assert "A recent recap in en-IN is 8 seconds long" in caplog.text
    assert "scared" not in caplog.text


def test_there_is_no_other_kind_of_recap(client: TestClient, book: str) -> None:
    assert error(open_recap(client, book, "one_chapter")) == (422, "invalid_input")


def test_it_works_with_the_free_fake_and_counts_nothing(client: TestClient, book: str) -> None:
    say(book, "It scared me.")

    recap = open_recap(client, book).json()

    assert recap["text_shown"] == "Last time, in chapter 4, it scared you."
    assert client.get(recap["audio_url"]).content == SOUND
    assert used() == {}


def answer(monkeypatch: pytest.MonkeyPatch, words: str | None) -> None:
    def type_it(_: str) -> str:
        if words is None:
            raise EOFError
        return words

    monkeypatch.setattr("builtins.input", type_it)


def count_some() -> tuple[str, str]:
    run("DELETE FROM speech_use")
    one, two = str(uuid4()), str(uuid4())
    for who, recaps in ((one, 2), (two, 1), ("everyone", 3)):
        run("INSERT INTO recap_use VALUES (:day, :who, :n)", day=limits.today(), who=who, n=recaps)
        run("INSERT INTO speech_use VALUES (:day, :who, 60)", day=limits.today(), who=who)
    return one, two


def test_everyones_limits_can_start_again(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    count_some()
    answer(monkeypatch, "yes")

    asyncio.run(reset_limits.main(None))

    assert run("SELECT * FROM recap_use") == run("SELECT * FROM speech_use") == []
    printed = capsys.readouterr().out
    assert "New recaps: 3 of 3" in printed
    assert "1.0 of 1000 minutes" in printed
    assert "about ₹5 more" in printed


def test_one_readers_limits_can_start_again(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    one, two = count_some()
    answer(monkeypatch, "yes")

    asyncio.run(reset_limits.main(UUID(one)))

    assert used() == {two: 1, "everyone": 3}
    run("DELETE FROM speech_use")


@pytest.mark.parametrize("words", ["", "y", "no", None])
def test_nothing_starts_again_without_a_yes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, words: str | None
) -> None:
    one, two = count_some()
    answer(monkeypatch, words)

    asyncio.run(reset_limits.main(None))

    assert used() == {one: 2, two: 1, "everyone": 3}
    run("DELETE FROM speech_use")


def test_old_counts_are_deleted(client: TestClient) -> None:
    run("INSERT INTO recap_use VALUES (:day, 'everyone', 3)", day=limits.today())
    run("UPDATE recap_use SET day = day - 1")

    async def tidy() -> None:
        engine = database.create_engine(load_settings().sqlalchemy_url)
        await usage.delete_old(database.create_sessions(engine))
        await engine.dispose()

    asyncio.run(tidy())

    assert used() == {}


def tell(client: TestClient, recap_id: str, reason: str = "too_formal") -> httpx2.Response:
    response: httpx2.Response = client.post(
        f"/v1/recaps/{recap_id}/feedback", json={"reason": reason}
    )
    return response


@pytest.fixture
def no_feedback() -> Iterator[None]:
    run("DELETE FROM recap_feedback")
    yield
    run("DELETE FROM recap_feedback")


@pytest.mark.usefixtures("no_feedback", "fake")
def test_a_reader_can_say_what_did_not_sound_right(client: TestClient, book: str) -> None:
    say(book, "It scared me.")
    recap = open_recap(client, book).json()

    response = tell(client, recap["id"])

    assert (response.status_code, response.content) == (204, b"")
    [saved] = run("SELECT * FROM recap_feedback")
    # Nothing else, so nobody can find out who it was
    assert saved._asdict() == {
        "id": saved.id,
        "day": limits.today(),
        "reason": "too_formal",
        "scope": "recent",
        "language": "en-IN",
        "voice": "aparna_en_companion",
        "mood": "tense",
    }
    query = "SELECT reader_id FROM requests WHERE endpoint LIKE '%/feedback'"
    assert {row.reader_id for row in run(query)} == {None}


@pytest.mark.usefixtures("no_feedback", "fake")
def test_only_the_first_answer_for_a_recap_counts(client: TestClient, book: str) -> None:
    say(book, "It scared me.")
    recap = open_recap(client, book).json()

    assert tell(client, recap["id"], "odd_voice").status_code == 204
    assert tell(client, recap["id"], "too_formal").status_code == 204

    assert [row.reason for row in run("SELECT reason FROM recap_feedback")] == ["odd_voice"]


@pytest.mark.usefixtures("no_feedback", "fake")
def test_feedback_is_only_for_your_own_recap(client: TestClient, book: str) -> None:
    say(book, "It scared me.")
    recap = open_recap(client, book).json()

    assert error(tell(client, recap["id"], "boring")) == (422, "invalid_input")
    assert error(tell(client, str(uuid4()))) == (404, "not_found")
    client.headers.update(new_reader(client))
    assert error(tell(client, recap["id"])) == (404, "not_found")
    assert run("SELECT * FROM recap_feedback") == []


def choose(client: TestClient, voice: str | None) -> None:
    assert client.patch("/v1/me", json={"voice": voice}).json()["voice"] == voice


def speakers(fake: FakeSarvam) -> list[str]:
    return [spoken["speaker"] for spoken in fake.spoken]


def test_a_new_recap_has_the_voice_they_chose(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    choose(client, "man")
    say(book, "It scared me.")

    open_recap(client, book)

    assert speakers(fake) == ["sarang_en_narration"]
    assert run("SELECT voice FROM recaps WHERE book_id = :book", book=book)[0].voice == (
        "sarang_en_narration"
    )


def test_another_voice_says_the_same_words_again(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book).json()
    choose(client, "man")

    response = open_recap(client, book)

    second = response.json()
    assert response.status_code == 201
    # A new ID, because the app keeps the sound by it
    assert second["id"] != first["id"]
    assert second["text_shown"] == first["text_shown"]
    assert error(client.get(first["audio_url"])) == (404, "not_found")
    # Written once, and spoken twice in the same mood
    assert fake.jobs == ["recap", "voice", "voice"]
    assert speakers(fake) == ["aparna_en_companion", "sarang_en_narration"]
    assert fake.spoken[0] | {"speaker": ""} == fake.spoken[1] | {"speaker": ""}
    assert set(used().values()) == {2}
    assert open_recap(client, book).json() == second


def test_choosing_what_already_speaks_is_free(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book).json()

    for voice in ("woman", None):
        choose(client, voice)
        assert open_recap(client, book).json() == first
    assert fake.jobs == ["recap", "voice"]


def test_a_better_voice_in_our_list_does_not_change_saved_recaps(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book).json()
    run("UPDATE recaps SET voice = 'aditi_en_stories' WHERE book_id = :book", book=book)

    assert open_recap(client, book).json() == first
    assert fake.jobs == ["recap", "voice"]


@pytest.mark.parametrize("scope", ["recent", "whole_book"])
def test_the_old_voice_plays_if_we_cannot_speak_now(
    client: TestClient, fake: FakeSarvam, book: str, scope: str
) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book, scope).json()
    choose(client, "man")
    # Too busy, so it cannot have charged us
    fake.voice = httpx2.Response(429)

    again = open_recap(client, book, scope)

    assert (again.status_code, again.json()) == (200, first)
    # It did not cost them anything
    assert set(used().values()) == {1}


def test_another_voice_for_the_whole_book_is_spoken_once(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    """After one sitting, both recaps are the same."""
    say(book, "It scared me.")
    open_recap(client, book, "whole_book")
    choose(client, "man")

    whole = open_recap(client, book, "whole_book")
    recent = open_recap(client, book)

    assert (whole.status_code, recent.status_code) == (201, 200)
    assert fake.jobs == ["recap", "voice", "voice"]


def test_the_old_voice_plays_after_the_daily_limit(
    client: TestClient, fake: FakeSarvam, book: str
) -> None:
    say(book, "It scared me.")
    first = open_recap(client, book).json()
    choose(client, "man")
    other = add_book(client, "Gaban")
    say(other, "She lied.")
    open_recap(client, other)

    # Two new ones are all they get in this test
    again = open_recap(client, book)

    assert (again.status_code, again.json()) == (200, first)
    assert fake.jobs == ["recap", "voice"] * 2
