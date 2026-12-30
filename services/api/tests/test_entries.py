import json
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from time import sleep
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text
from sqlalchemy.exc import OperationalError

from app.clients import sarvam
from app.clients.sarvam import Sarvam
from app.core.settings import load_settings
from app.main import app
from app.schemas.entries import EntryResponse
from app.services import limits, recordings
from app.services.audio import RATE, to_wav
from app.services.recordings import Recordings
from app.services.takeaways import LANGUAGES
from tests.sounds import hum, recording, silence

pytestmark = pytest.mark.usefixtures("tables")

type Answer = httpx2.Response | Exception

WORDS = "मुझे ending पसंद आई"
LATIN = "Mujhe ending pasand aayi"
LATIN_TAKEAWAY = "ending pasand aayi"
# Three parts, of 20, 16 and 26 seconds
LONG = to_wav(hum(20) + silence(0.6) + hum(15) + silence(0.6) + hum(26))


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def heard(words: str = WORDS, language: str | None = "hi-IN") -> httpx2.Response:
    return httpx2.Response(200, json={"transcript": words, "language_code": language})


def noted(*takeaways: str, mood: str = "happy") -> httpx2.Response:
    notes = [{"note": takeaway, "about": "book", "kind": "event"} for takeaway in takeaways]
    return answered({"notes": notes, "mood": mood})


def in_english_letters(*texts: str) -> httpx2.Response:
    return answered({"texts_in_roman_script": texts})


def answered(answer: object) -> httpx2.Response:
    content = json.dumps(answer)
    return httpx2.Response(
        200,
        json={
            "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 50},
        },
    )


class FakeSarvam:
    """Answers in order, and remembers what it was sent. Notes are always the same."""

    def __init__(
        self,
        *speech: Answer,
        notes: Answer | None = None,
        rewritten: Answer | None = None,
        slow: float = 0,
    ) -> None:
        self._speech = iter(speech)
        self._notes = notes or noted("ending पसंद आई")
        self._rewritten = rewritten or in_english_letters(LATIN, LATIN_TAKEAWAY)
        self._slow = slow
        self.speech: list[httpx2.Request] = []
        self.chats: list[dict[str, Any]] = []
        app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        sleep(self._slow)
        if request.url.path == "/speech-to-text":
            self.speech.append(request)
            answer = next(self._speech)
        else:
            self.chats.append(json.loads(request.content))
            job = self.chats[-1]["response_format"]["json_schema"]["name"]
            answer = self._rewritten if job == "script" else self._notes
        if isinstance(answer, Exception):
            raise answer
        return answer


def by_length(answers: dict[int, Answer]) -> Callable[[httpx2.Request], httpx2.Response]:
    def handler(request: httpx2.Request) -> httpx2.Response:
        if request.url.path != "/speech-to-text":
            return noted("one")
        answer = answers.pop(round(len(request.content) / (2 * RATE)))
        if isinstance(answer, Exception):
            raise answer
        return answer

    return handler


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """A guest who already has a token."""
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    run("DELETE FROM speech_use")
    with TestClient(app) as test_client:
        test_client.headers.update(new_reader(test_client))
        yield test_client
    run("DELETE FROM speech_use")


def new_reader(client: TestClient) -> dict[str, str]:
    return {"Authorization": f"Bearer {client.post('/v1/readers').json()['token']}"}


@pytest.fixture
def book(client: TestClient) -> str:
    return add_book(client)


def add_book(client: TestClient, title: str = "Godan", author: str = "Premchand") -> str:
    book_id: str = client.post("/v1/books", json={"title": title, "author": author}).json()["id"]
    return book_id


def speak(
    client: TestClient,
    book: str,
    *,
    audio: bytes | None = None,
    client_id: str | None = None,
    chapter: str | None = "4",
    new_session: bool | None = None,
    headers: dict[str, str] | None = None,
) -> httpx2.Response:
    data = {"client_id": client_id or str(uuid4())}
    if chapter is not None:
        data["chapter"] = chapter
    if new_session is not None:
        data["new_session"] = str(new_session).lower()
    return client.post(
        f"/v1/books/{book}/entries",
        files={"audio": ("My diary.m4a", recording() if audio is None else audio, "audio/x-m4a")},
        data=data,
        headers=headers,
    )


def error(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def test_a_recording_becomes_an_entry(client: TestClient, book: str) -> None:
    fake = FakeSarvam(heard())

    response = speak(client, book, client_id="abc-1")

    assert response.status_code == 201
    entry = response.json()
    assert entry == {
        "id": entry["id"],
        "book_id": book,
        "client_id": "abc-1",
        "chapter": "4",
        "page": None,
        "percent": None,
        "at_least": None,
        "language": "hi-IN",
        "mood": "happy",
        "has_idea": False,
        "transcript": WORDS,
        "transcript_shown": WORDS,
        "takeaways": ["ending पसंद आई"],
        "recap_available": True,
        "typed": False,
        "created_at": entry["created_at"],
    }
    assert WORDS in fake.chats[0]["messages"][1]["content"]
    assert recording() in fake.speech[0].content


def test_the_book_knows_about_its_entries(client: TestClient, book: str) -> None:
    other = add_book(client, "Newer book")
    FakeSarvam(heard(), heard(), heard())
    speak(client, book, chapter="4")
    speak(client, book, chapter=" Part \n 2 ")
    last = speak(client, book, chapter=None).json()

    first, second = client.get("/v1/books").json()

    # Read last, so it comes before a book that was added later
    assert (first["id"], second["id"]) == (book, other)
    # The last one did not say a chapter
    assert (first["last_chapter"], first["entry_count"]) == ("Part 2", 3)
    assert first["last_read_at"] == last["created_at"]
    assert (second["last_chapter"], second["entry_count"]) == (None, 0)
    # Adding it again gives back the same
    again = client.post("/v1/books", json={"title": "Godan", "author": "Premchand"})
    assert (again.status_code, again.json()) == (200, first)


def test_the_recording_is_not_saved(client: TestClient, book: str) -> None:
    FakeSarvam(heard())

    speak(client, book)

    [row] = run("SELECT entries::text AS everything FROM entries WHERE book_id = :id", id=book)
    assert "diary" not in row.everything
    assert len(row.everything) < 1000


def test_the_title_and_author_are_hints(client: TestClient) -> None:
    fake = FakeSarvam(heard())

    speak(client, add_book(client, "गोदान, a novel", "Premchand"))

    assert '["गोदान a novel", "Premchand"]'.encode() in fake.speech[0].content


def test_long_hints_are_shortened(client: TestClient) -> None:
    fake = FakeSarvam(heard())

    speak(client, add_book(client, "The very long story " * 5, "x" * 100))

    [hints] = [
        json.loads(part.partition(b"\r\n\r\n")[2].partition(b"\r\n--")[0])
        for part in fake.speech[0].content.split(b"form-data; name=")
        if part.startswith(b'"keyterms"')
    ]
    assert hints == [("The very long story " * 4)[:63], "x" * 64]
    assert all(len(hint) <= 64 for hint in hints)


def test_the_same_recording_sent_again_costs_nothing(client: TestClient, book: str) -> None:
    fake = FakeSarvam(heard())

    first = speak(client, book, client_id="once")
    again = speak(client, book, client_id="once", chapter="9")

    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json() == first.json()
    assert (len(fake.speech), len(fake.chats)) == (1, 1)


def test_sent_again_while_the_first_is_still_running(client: TestClient, book: str) -> None:
    """A weak connection does this."""
    fake = FakeSarvam(heard(), slow=0.2)

    with ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda _: speak(client, book, client_id="once"), range(3)))

    assert sorted(answer.status_code for answer in answers) == [200, 200, 201]
    assert len({answer.json()["id"] for answer in answers}) == 1
    assert (len(fake.speech), len(fake.chats)) == (1, 1)


def test_the_same_name_in_another_book_is_another_entry(client: TestClient, book: str) -> None:
    FakeSarvam(heard(), heard())

    first = speak(client, book, client_id="once")
    second = speak(client, add_book(client, "Another"), client_id="once")

    assert (first.status_code, second.status_code) == (201, 201)


@pytest.mark.parametrize("problem", [httpx2.Response(500), httpx2.ReadTimeout("slow"), noted("")])
def test_without_takeaways_the_words_are_still_saved(
    client: TestClient, book: str, problem: Answer
) -> None:
    FakeSarvam(heard(), notes=problem)

    response = speak(client, book)

    assert response.status_code == 201
    assert response.json()["transcript"] == WORDS
    assert response.json()["takeaways"] == []


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (httpx2.Response(500), (503, "sarvam_unavailable")),
        (httpx2.Response(400), (422, "audio_unreadable")),
        (heard(" ", None), (422, "no_speech")),
    ],
)
def test_if_speech_fails_nothing_is_saved(
    client: TestClient, book: str, answer: Answer, expected: tuple[int, str]
) -> None:
    fake = FakeSarvam(answer)

    assert error(speak(client, book)) == expected

    assert fake.chats == []
    assert client.get("/v1/books").json()[0]["entry_count"] == 0


def lengths(requests: Sequence[httpx2.Request]) -> list[int]:
    return sorted(round(len(request.content) / (2 * RATE)) for request in requests)


def test_a_second_try_only_sends_the_parts_that_failed(client: TestClient, book: str) -> None:
    answers: dict[int, Answer] = {
        20: heard("First,"),
        16: httpx2.Response(500),
        26: heard("the end."),
    }
    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(by_length(answers)))
    assert error(speak(client, book, audio=LONG, client_id="long")) == (503, "sarvam_unavailable")

    fake = FakeSarvam(heard("then"))
    response = speak(client, book, audio=LONG, client_id="long")

    assert response.json()["transcript"] == "First, then the end."
    assert lengths(fake.speech) == [16]
    [everyone] = run("SELECT seconds FROM speech_use WHERE who = 'everyone'")
    # Sarvam may have charged for the part that failed, so that one counts twice
    assert everyone.seconds == pytest.approx(62.2 + 15.6, abs=1)


def test_words_are_kept_if_the_database_fails(
    client: TestClient, book: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: object, **__: object) -> None:
        raise OperationalError("INSERT", {}, Exception("down"))

    fake = FakeSarvam(heard())
    with monkeypatch.context() as patch:
        patch.setattr("app.repositories.entries.add", broken)
        assert error(speak(client, book, client_id="once")) == (500, "server_error")

    assert speak(client, book, client_id="once").status_code == 201
    assert len(fake.speech) == 1


def test_words_are_forgotten_once_saved_or_after_a_day(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    monkeypatch.setattr(recordings, "monotonic", lambda: now)
    monkeypatch.setattr(recordings, "REMEMBER_AT_MOST", 2)
    memory, reader = Recordings(), uuid4()
    words = sarvam.Transcript("words", "en-IN")

    memory.heard(reader, b"a")[0] = words
    assert memory.heard(reader, b"a") == {0: words}
    # Someone else with the very same recording learns nothing
    assert memory.heard(uuid4(), b"a") == {}
    memory.forget(reader, b"a")
    assert memory.heard(reader, b"a") == {}

    memory.heard(reader, b"a")[0] = words
    now = 24 * 60 * 60
    assert memory.heard(reader, b"a") == {}

    memory.heard(reader, b"b")[0] = words
    memory.heard(reader, b"c")
    memory.heard(reader, b"d")
    assert memory.heard(reader, b"b") == {}


@pytest.mark.parametrize(("language", "spoken"), [("od-IN", True), ("ur-IN", False), (None, False)])
def test_a_language_bulbul_cannot_speak_has_no_recap(
    client: TestClient, book: str, language: str | None, spoken: bool
) -> None:
    FakeSarvam(heard("کہانی اچھی تھی", language))

    response = speak(client, book)

    assert response.status_code == 201
    assert response.json()["recap_available"] is spoken


def test_every_language_we_can_speak_has_a_name_in_the_prompt() -> None:
    now = "2026-12-27T14:05:00Z"
    for language in LANGUAGES:
        entry = EntryResponse.model_validate(
            {"id": uuid4(), "book_id": uuid4(), "client_id": "a", "chapter": "", "mood": "sad"}
            | {"language": language, "transcript": "a", "transcript_shown": "a"}
            | {"takeaways": [], "created_at": now}
        )
        assert entry.recap_available


def test_other_readers_cannot_add_to_my_book(client: TestClient, book: str) -> None:
    fake = FakeSarvam()

    assert error(speak(client, book, headers=new_reader(client))) == (404, "not_found")
    assert error(speak(client, str(uuid4()))) == (404, "not_found")
    assert fake.speech == []


def test_the_daily_limit_comes_before_sarvam(client: TestClient, book: str) -> None:
    almost = load_settings().daily_speech_seconds - 5
    run("INSERT INTO speech_use VALUES (:day, 'everyone', :used)", day=limits.today(), used=almost)
    fake = FakeSarvam()

    # It is 1 second long, but counts as 10
    assert error(speak(client, book)) == (429, "daily_limit")
    assert fake.speech == []


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"client_id": "a b"}, "client_id"),
        ({"client_id": "x" * 65}, "client_id"),
        ({"chapter": "x" * 101}, "chapter"),
    ],
)
def test_wrong_input_is_refused(
    client: TestClient, book: str, change: dict[str, str], field: str
) -> None:
    fake = FakeSarvam()

    response = speak(client, book, **change)  # type: ignore[arg-type]

    assert error(response) == (422, "invalid_input")
    assert response.json()["error"]["message"] == f"Something is missing or wrong: {field}."
    assert fake.speech == []


@pytest.mark.parametrize(
    ("sent", "message"), [({}, "client_id"), ({"client_id": "a"}, "recording")]
)
def test_the_client_id_and_something_they_said_are_needed(
    client: TestClient, book: str, sent: dict[str, str], message: str
) -> None:
    response = client.post(f"/v1/books/{book}/entries", data=sent)

    assert error(response) == (422, "invalid_input")
    assert message in response.json()["error"]["message"]


def test_numbers_are_saved_but_not_words(client: TestClient, book: str) -> None:
    run("DELETE FROM requests")
    run("DELETE FROM sarvam_calls")
    FakeSarvam(heard())

    speak(client, book)

    [request] = run("SELECT * FROM requests")
    assert (request.endpoint, request.status) == ("POST /v1/books/{book_id}/entries", 201)
    calls = run("SELECT * FROM sarvam_calls ORDER BY job")
    assert [(call.job, call.unit, call.amount_in, call.amount_out) for call in calls] == [
        ("speech", "seconds", 1, None),
        ("takeaways", "tokens", 400, 50),
    ]
    assert WORDS not in str(calls) + str(request)


def test_it_works_with_the_free_fake(client: TestClient, book: str) -> None:
    entry = speak(client, book).json()

    assert entry["transcript"]
    assert entry["takeaways"]


def test_entries_are_listed_newest_first(client: TestClient, book: str) -> None:
    FakeSarvam(heard("one"), heard("two"), heard("other"))
    assert client.get(f"/v1/books/{book}/entries").json() == []
    first, second = speak(client, book).json(), speak(client, book).json()
    speak(client, add_book(client, "Another"))

    response = client.get(f"/v1/books/{book}/entries")

    assert response.status_code == 200
    assert response.json() == [second, first]


def test_takeaways_and_chapter_can_be_corrected(client: TestClient, book: str) -> None:
    FakeSarvam(heard())
    entry = speak(client, book).json()
    address = f"/v1/entries/{entry['id']}"

    corrected = client.patch(address, json={"takeaways": [" It was  his\nuncle ", "Loved it"]})
    entry |= {"takeaways": ["It was his uncle", "Loved it"]}
    assert (corrected.status_code, corrected.json()) == (200, entry)

    entry |= {"chapter": "Prologue"}
    assert client.patch(address, json={"chapter": "Prologue"}).json() == entry
    entry |= {"takeaways": [], "chapter": ""}
    assert client.patch(address, json={"takeaways": [], "chapter": ""}).json() == entry
    assert client.get(f"/v1/books/{book}/entries").json() == [entry]


@pytest.mark.parametrize("change", [{}, {"chapter": None, "takeaways": None}])
def test_changing_nothing_changes_nothing(
    client: TestClient, book: str, change: dict[str, None]
) -> None:
    FakeSarvam(heard())
    entry = speak(client, book).json()

    assert client.patch(f"/v1/entries/{entry['id']}", json=change).json() == entry
    [row] = run("SELECT edited_at FROM entries WHERE id = :id", id=entry["id"])
    assert row.edited_at is None


def test_what_was_said_cannot_be_changed(client: TestClient, book: str) -> None:
    FakeSarvam(heard())
    entry = speak(client, book).json()

    changed = client.patch(f"/v1/entries/{entry['id']}", json={"transcript": "x", "mood": "sad"})

    assert changed.json() == entry


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"takeaways": ["fine", " "]}, "takeaways"),
        ({"takeaways": ["x" * 1001]}, "takeaways"),
        ({"takeaways": ["x"] * 51}, "takeaways"),
        ({"takeaways": "one"}, "takeaways"),
        ({"chapter": "x" * 101}, "chapter"),
    ],
)
def test_a_wrong_correction_is_refused(
    client: TestClient, book: str, change: dict[str, object], field: str
) -> None:
    FakeSarvam(heard())
    entry = speak(client, book).json()

    response = client.patch(f"/v1/entries/{entry['id']}", json=change)

    assert error(response) == (422, "invalid_input")
    assert response.json()["error"]["message"] == f"Something is missing or wrong: {field}."
    assert client.get(f"/v1/books/{book}/entries").json() == [entry]


def test_an_entry_can_begin_a_session_of_its_own(client: TestClient, book: str) -> None:
    FakeSarvam(heard(), heard(), heard(), heard())
    speak(client, book)
    first = speak(client, book, new_session=True).json()
    speak(client, book, new_session=False)
    speak(client, book)
    begins = "SELECT new_session FROM entries WHERE book_id = :book ORDER BY created_at"

    assert [row.new_session for row in run(begins, book=book)] == [False, True, False, False]

    client.delete(f"/v1/entries/{first['id']}")

    # The next one of that session now begins it
    assert [row.new_session for row in run(begins, book=book)] == [False, True, False]


def test_an_entry_can_be_deleted(client: TestClient, book: str) -> None:
    FakeSarvam(heard(), heard())
    keep, drop = speak(client, book, chapter="1").json(), speak(client, book, chapter="2").json()

    response = client.delete(f"/v1/entries/{drop['id']}")

    assert (response.status_code, response.content) == (204, b"")
    assert client.get(f"/v1/books/{book}/entries").json() == [keep]
    [saved] = client.get("/v1/books").json()
    assert (saved["last_chapter"], saved["entry_count"]) == ("1", 1)
    assert run("SELECT id FROM entries WHERE id = :id", id=drop["id"]) == []


def test_other_readers_cannot_see_change_or_delete_my_entries(
    client: TestClient, book: str
) -> None:
    FakeSarvam(heard())
    entry = speak(client, book).json()
    stranger = new_reader(client)

    for reader, book_id, entry_id in (
        (stranger, book, entry["id"]),
        (None, str(uuid4()), str(uuid4())),
    ):
        address = f"/v1/entries/{entry_id}"
        for response in (
            client.get(f"/v1/books/{book_id}/entries", headers=reader),
            client.patch(address, headers=reader, json={"chapter": "x"}),
            client.patch(address, headers=reader, json={}),
            client.delete(address, headers=reader),
        ):
            assert error(response) == (404, "not_found")
    assert client.get(f"/v1/books/{book}/entries").json() == [entry]


def test_a_reader_can_see_english_letters(client: TestClient, book: str) -> None:
    client.patch("/v1/me", json={"script": "latin"})
    fake = FakeSarvam(heard())

    entry = speak(client, book).json()

    assert (entry["transcript"], entry["transcript_shown"]) == (WORDS, LATIN)
    assert entry["takeaways"] == [LATIN_TAKEAWAY]
    assert [chat["messages"][1]["content"] for chat in fake.chats] == [
        f"Write every note in Hindi. The reader said:\n\n{WORDS}",
        f'Rewrite these in English letters:\n\n["{WORDS}", "ending पसंद आई"]',
    ]


def test_only_texts_in_another_script_are_rewritten(client: TestClient, book: str) -> None:
    client.patch("/v1/me", json={"script": "latin"})
    fake = FakeSarvam(
        heard(),
        notes=noted("Loved it", "ending पसंद आई"),
        rewritten=in_english_letters("x" * 20, "y"),
    )

    entry = speak(client, book).json()

    # The last one is far too short to be the same words
    assert entry["transcript_shown"] == "x" * 20
    assert entry["takeaways"] == ["Loved it", "ending पसंद आई"]
    texts = fake.chats[1]["response_format"]["json_schema"]["schema"]["properties"]
    assert texts["texts_in_roman_script"]["minItems"] == 2
    assert texts["texts_in_roman_script"]["maxItems"] == 2


@pytest.mark.parametrize("script", [None, "native"])
def test_others_see_it_the_way_it_was_written(
    client: TestClient, book: str, script: str | None
) -> None:
    client.patch("/v1/me", json={"script": script})
    fake = FakeSarvam(heard())

    assert speak(client, book).json()["transcript_shown"] == WORDS
    assert len(fake.chats) == 1


def test_english_needs_no_rewriting(client: TestClient, book: str) -> None:
    client.patch("/v1/me", json={"script": "latin"})
    fake = FakeSarvam(
        heard("I don\u2019t trust him \u2014 a café, at 5 o\u2019clock\u2026", "en-IN"),
        notes=noted("I don\u2019t trust him"),
    )

    speak(client, book)

    [asked] = fake.chats
    assert "Write every note in English. " in asked["messages"][1]["content"]


@pytest.mark.parametrize(
    "problem",
    [
        httpx2.Response(500),
        httpx2.ReadTimeout("slow"),
        in_english_letters("", ""),
        in_english_letters(WORDS, "ending पसंद आई"),
        in_english_letters("Mujhe", "end"),
        in_english_letters("I liked the ending. " * 5, "I liked the ending. " * 5),
        in_english_letters(LATIN),
        answered({"other": LATIN}),
    ],
    ids=[
        "failed",
        "slow",
        "empty",
        "not rewritten",
        "too short",
        "too long",
        "one is missing",
        "another shape",
    ],
)
def test_if_rewriting_goes_wrong_the_words_stay_as_they_were(
    client: TestClient, book: str, problem: Answer
) -> None:
    client.patch("/v1/me", json={"script": "latin"})
    FakeSarvam(heard(), rewritten=problem)

    response = speak(client, book)

    assert response.status_code == 201
    assert response.json()["transcript_shown"] == WORDS
    assert response.json()["takeaways"] == ["ending पसंद आई"]


def test_the_free_fake_can_write_english_letters(client: TestClient, book: str) -> None:
    client.patch("/v1/me", json={"script": "latin"})

    entries = [speak(client, book, audio=recording(0.1, 100 + n)).json() for n in range(20)]

    assert len({entry["language"] for entry in entries}) == 5
    for entry in entries:
        for shown in (entry["transcript_shown"], *entry["takeaways"]):
            assert shown.isascii()
