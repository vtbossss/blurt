"""People who type instead of speaking."""

import json
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from time import sleep
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Row, create_engine, text

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.core.settings import load_settings
from app.main import app
from app.services.limits import SpeechLimits
from tests.sounds import recording

pytestmark = pytest.mark.usefixtures("tables")

HINGLISH = "mujhe uske bhai pe bharosa nahi hai yaar"
HINDI = "मुझे उसके भाई पे भरोसा नहीं है"
TAMIL = "அவன் ஏன் பொய் சொன்னான்?"
NOTE = "उसके भाई पे भरोसा नहीं है"
NOTE_IN_LATIN = "uske bhai pe bharosa nahi hai"
DOWN = httpx2.Response(500, json={"error": {"code": "internal_server_error"}})


def run(query: str, **values: object) -> list[Row[Any]]:
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.begin() as connection:
        result = connection.execute(text(query), values)
        rows = list(result) if result.returns_rows else []
    engine.dispose()
    return rows


def answered(answer: object) -> httpx2.Response:
    message = {"content": json.dumps(answer)}
    usage = {"prompt_tokens": 100, "completion_tokens": 10}
    choice = {"finish_reason": "stop", "message": message}
    return httpx2.Response(200, json={"choices": [choice], "usage": usage})


class FakeSarvam:
    """A Sarvam that costs credits. Remembers which jobs it was asked to do."""

    def __init__(
        self, language: str = "Hindi", slow: float = 0, **others: httpx2.Response | Exception
    ) -> None:
        notes = [{"note": NOTE, "about": "book", "kind": "guess"}]
        self._answers: dict[str, httpx2.Response | Exception] = {
            "language": answered({"language": language}),
            "takeaways": answered({"notes": notes, "mood": "tense"}),
            "script": answered({"texts_in_roman_script": [NOTE_IN_LATIN]}),
            "chapter": answered({"chapter": None}),
        } | others
        self.shape: dict[str, Any] = {}
        self._slow = slow
        self.jobs: list[str] = []
        self.asked: dict[str, str] = {}
        app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        sleep(self._slow)
        body = json.loads(request.content)
        job = body["response_format"]["json_schema"]["name"]
        self.jobs.append(job)
        self.asked[job] = body["messages"][1]["content"]
        answer = self._answers[job]
        if job == "takeaways":
            self.shape = body["response_format"]["json_schema"]["schema"]["$defs"]["Note"]
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    run("DELETE FROM speech_use")
    with TestClient(app) as test_client:
        token = test_client.post("/v1/readers").json()["token"]
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    run("DELETE FROM speech_use")


@pytest.fixture
def book(client: TestClient) -> str:
    book_id: str = client.post("/v1/books", json={"title": "A", "author": "B"}).json()["id"]
    return book_id


def write(
    client: TestClient, book: str, words: str, client_id: str | None = None
) -> httpx2.Response:
    data = {"text": words, "client_id": client_id or str(uuid4())}
    return client.post(f"/v1/books/{book}/entries", data=data)


def error(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


def used() -> float:
    """What the reader has used today, in seconds. The address has its own row."""
    query = "SELECT seconds FROM speech_use WHERE who = 'everyone'"
    return next((row.seconds for row in run(query)), 0)


def test_typed_words_become_an_entry(client: TestClient, book: str) -> None:
    fake = FakeSarvam()

    response = write(client, book, HINDI, "typed-1")

    assert response.status_code == 201
    entry = response.json()
    assert entry == {
        "id": entry["id"],
        "book_id": book,
        "client_id": "typed-1",
        "chapter": "",
        "page": None,
        "percent": None,
        "at_least": None,
        "language": "hi-IN",
        "mood": "tense",
        "has_idea": False,
        "transcript": HINDI,
        "transcript_shown": HINDI,
        "takeaways": [NOTE],
        "recap_available": True,
        "typed": True,
        "created_at": entry["created_at"],
    }
    assert fake.asked["language"].endswith(HINDI)
    assert fake.asked["takeaways"] == f"Write every note in Hindi. The reader said:\n\n{HINDI}"
    assert client.get(f"/v1/books/{book}/entries").json() == [entry]


def test_hindi_in_english_letters_comes_back_in_them(client: TestClient, book: str) -> None:
    """Straight away. Through native script, "dadu" once became "dada"."""
    notes = [{"note": NOTE_IN_LATIN, "about": "book", "kind": "guess"}]
    fake = FakeSarvam(takeaways=answered({"notes": notes, "mood": "tense"}))

    entry = write(client, book, HINGLISH).json()

    assert entry["language"] == "hi-IN"
    assert entry["transcript"] == entry["transcript_shown"] == HINGLISH
    assert entry["takeaways"] == [NOTE_IN_LATIN]
    assert fake.jobs == ["language", "takeaways"]
    assert fake.asked["takeaways"].startswith("Write every note in Hindi, but in English letters")
    note = fake.shape["properties"]["note_in_Hindi_in_English_letters"]
    assert note["pattern"] == "^[ -~]+$"


def test_only_long_ones_are_asked_to_get_much_shorter(client: TestClient, book: str) -> None:
    """Short ones keep their own words, because rewriting them once changed who cried."""
    asked = []
    for words in (HINGLISH, (HINGLISH + ". ") * 10):
        fake = FakeSarvam()
        write(client, book, words)
        asked.append("much shorter" in fake.asked["takeaways"])

    assert asked == [False, True]


def test_if_sarvam_uses_the_other_letters_anyway_we_rewrite_them(
    client: TestClient, book: str
) -> None:
    fake = FakeSarvam()

    assert write(client, book, HINGLISH).json()["takeaways"] == [NOTE_IN_LATIN]
    assert fake.jobs == ["language", "takeaways", "script"]


def test_a_short_typed_text_can_have_more_takeaways_than_speech(
    client: TestClient, book: str
) -> None:
    """Typed words have no "umm". With the limits of speech, the reason they cried was lost."""
    notes = [
        {"note": note, "about": "book", "kind": "event"} for note in ("One.", "Two.", "Three.")
    ]
    FakeSarvam("English", takeaways=answered({"notes": notes, "mood": "sad"}))

    entry = write(
        client, book, "It was slow. But then he phones his mother, and I cried. " * 2
    ).json()

    assert entry["takeaways"] == ["One.", "Two.", "Three."]


@pytest.mark.parametrize(
    ("script", "words", "takeaway"),
    [
        # What they chose in Settings comes before how they typed this once
        ("native", HINGLISH, NOTE),
        ("latin", HINDI, NOTE_IN_LATIN),
        (None, HINDI, NOTE),
    ],
)
def test_the_setting_decides_about_takeaways_but_never_changes_their_words(
    client: TestClient, book: str, script: str | None, words: str, takeaway: str
) -> None:
    client.patch("/v1/me", json={"script": script})
    FakeSarvam()

    entry = write(client, book, words).json()

    assert entry["transcript_shown"] == words
    assert entry["takeaways"] == [takeaway]


@pytest.mark.parametrize(
    ("words", "language"),
    [
        (TAMIL, "ta-IN"),
        ("গল্পটা খুব সুন্দর", "bn-IN"),
        ("ਮੈਨੂੰ ਕਿਤਾਬ ਪਸੰਦ ਆਈ", "pa-IN"),
        ("મને વાર્તા ગમી", "gu-IN"),
        ("ମୋତେ ଗପଟି ଭଲ ଲାଗିଲା", "od-IN"),
        ("కథ చాలా బాగుంది", "te-IN"),
        ("ಕಥೆ ತುಂಬಾ ಚೆನ್ನಾಗಿದೆ", "kn-IN"),
        ("കഥ എനിക്ക് ഇഷ്ടമായി", "ml-IN"),
        ("இந்த chapter ரொம்ப நல்லா இருந்தது", "ta-IN"),
    ],
)
def test_a_script_with_one_language_costs_nothing_to_find(
    client: TestClient, book: str, words: str, language: str
) -> None:
    fake = FakeSarvam("English")

    assert write(client, book, words).json()["language"] == language
    assert "language" not in fake.jobs


@pytest.mark.parametrize(
    ("words", "answer", "language"),
    [
        ("मला हे पुस्तक खूप आवडले", "Marathi", "mr-IN"),
        ("I loved কাবুলিওয়ালা, and how he misses his daughter", "English", "en-IN"),
        ("enakku romba pudichirundhadhu", "Tamil", "ta-IN"),
    ],
)
def test_sarvam_looks_if_the_letters_cannot_tell(
    client: TestClient, book: str, words: str, answer: str, language: str
) -> None:
    FakeSarvam(answer)

    assert write(client, book, words).json()["language"] == language


def test_another_language_is_saved_but_has_no_recap(client: TestClient, book: str) -> None:
    FakeSarvam("another language")

    entry = write(client, book, "J'ai adoré ce chapitre").json()

    assert (entry["language"], entry["recap_available"]) == (None, False)
    assert entry["takeaways"] == [NOTE]


def test_line_breaks_stay_and_the_ends_are_tidied(client: TestClient, book: str) -> None:
    FakeSarvam("English")

    entry = write(client, book, "  He lied.\r\n\r\nWhy?\u0000  \n ").json()

    assert entry["transcript_shown"] == "He lied.\n\nWhy?"


def test_sent_twice_it_is_saved_once(client: TestClient, book: str) -> None:
    fake = FakeSarvam(slow=0.1)

    with ThreadPoolExecutor(3) as pool:
        answers = list(pool.map(lambda _: write(client, book, HINDI, "same"), range(3)))

    assert sorted(answer.status_code for answer in answers) == [200, 200, 201]
    assert len({answer.json()["id"] for answer in answers}) == 1
    assert fake.jobs == ["language", "takeaways"]


@pytest.mark.parametrize("words", ["", " \n ", "\u0000", "x" * 3001])
def test_nothing_or_too_much_is_refused(client: TestClient, book: str, words: str) -> None:
    fake = FakeSarvam()

    assert error(write(client, book, words)) == (422, "invalid_input")
    assert fake.jobs == []


@pytest.mark.parametrize("letter", ["x", "க"])
def test_letters_are_counted_and_not_bytes(client: TestClient, book: str, letter: str) -> None:
    FakeSarvam("English")

    assert write(client, book, f" {letter * 3000}\n").status_code == 201


def test_a_recording_and_text_together_are_refused(client: TestClient, book: str) -> None:
    fake = FakeSarvam()

    response = client.post(
        f"/v1/books/{book}/entries",
        files={"audio": ("a.m4a", recording(), "audio/x-m4a")},
        data={"text": HINDI, "client_id": "both"},
    )

    assert error(response) == (422, "invalid_input")
    assert fake.jobs == []


@pytest.mark.parametrize("problem", [DOWN, httpx2.ConnectError("down"), answered({"no": 1})])
def test_without_a_language_nothing_is_saved_and_they_can_try_again(
    client: TestClient, book: str, problem: httpx2.Response | Exception
) -> None:
    failing = FakeSarvam()
    failing._answers["language"] = problem

    response = write(client, book, HINGLISH, "again")

    assert error(response) == (503, "sarvam_unavailable")
    assert response.json()["error"]["retry"] is True
    FakeSarvam()
    assert write(client, book, HINGLISH, "again").status_code == 201


def test_without_takeaways_the_words_are_still_saved(client: TestClient, book: str) -> None:
    FakeSarvam(takeaways=DOWN)

    entry = write(client, book, HINDI).json()

    assert (entry["transcript"], entry["takeaways"], entry["mood"]) == (HINDI, [], "neutral")


def test_each_one_counts_as_a_short_recording(client: TestClient, book: str) -> None:
    app.state.speech_limits = SpeechLimits(
        each_reader=20, each_address=99, everyone=99, at_least=10
    )
    fake = FakeSarvam()

    assert [write(client, book, HINDI).status_code for _ in range(2)] == [201, 201]
    refused = write(client, book, HINDI)

    assert error(refused) == (429, "daily_limit")
    assert "tomorrow" in refused.json()["error"]["message"]
    assert used() == 20
    assert fake.jobs == ["language", "takeaways"] * 2


@pytest.mark.parametrize(
    ("limits", "message"),
    [
        (SpeechLimits(each_reader=99, each_address=99, everyone=5, at_least=10), "Blurt has"),
        (SpeechLimits(each_reader=99, each_address=5, everyone=99, at_least=10), "connection"),
    ],
)
def test_it_shares_the_limits_of_speech(
    client: TestClient, book: str, limits: SpeechLimits, message: str
) -> None:
    app.state.speech_limits = limits
    FakeSarvam()

    refused = write(client, book, HINDI)

    assert error(refused) == (429, "daily_limit")
    assert message in refused.json()["error"]["message"]


def test_it_comes_back_if_sarvam_did_no_work(client: TestClient, book: str) -> None:
    failing = FakeSarvam()
    failing._answers["language"] = httpx2.ConnectError("down")

    write(client, book, HINGLISH)

    assert used() == 0


def test_a_tamil_note_counts_too(client: TestClient, book: str) -> None:
    """Finding its language is free, but its takeaways are not."""
    FakeSarvam()

    write(client, book, TAMIL)

    assert used() == 10


def test_only_numbers_are_kept_about_it(client: TestClient, book: str) -> None:
    run("DELETE FROM requests")
    run("DELETE FROM sarvam_calls")
    FakeSarvam()

    write(client, book, HINGLISH)

    calls = run("SELECT * FROM sarvam_calls")
    assert sorted(call.job for call in calls) == ["language", "script", "takeaways"]
    assert HINGLISH not in str(calls) + str(run("SELECT * FROM requests"))


def test_a_recap_shows_the_letters_they_typed(client: TestClient, book: str) -> None:
    app.state.sarvam = create_fake_sarvam()
    write(client, book, "Mujhe uske bhai pe bharosa nahi hai.")

    recap = client.post(f"/v1/books/{book}/recaps", json={"scope": "recent"}).json()

    assert recap["language"] == "hi-IN"
    assert "bharosa" in recap["text_shown"]


@pytest.mark.parametrize(
    ("words", "language"),
    [
        ("Mujhe uske bhai pe bharosa nahi hai.", "hi-IN"),
        ("Avan yen poi sonnaannu puriyala.", "ta-IN"),
        ("I think the lawyer knew.", "en-IN"),
        (HINDI, "hi-IN"),
    ],
)
def test_it_works_with_the_free_fake(
    client: TestClient, book: str, words: str, language: str
) -> None:
    app.state.sarvam = create_fake_sarvam()

    entry = write(client, book, words).json()

    assert entry["language"] == language
    assert entry["takeaways"]


def test_the_fake_can_fail_only_at_takeaways(client: TestClient, book: str) -> None:
    app.state.sarvam = create_fake_sarvam("no_takeaways")

    entry = write(client, book, "Mujhe uske bhai pe bharosa nahi hai.").json()

    assert (entry["language"], entry["takeaways"]) == ("hi-IN", [])
