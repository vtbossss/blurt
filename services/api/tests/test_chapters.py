"""The chapter, only when someone says it themselves."""

import asyncio
import json
from collections.abc import Iterator
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.main import app
from app.services import chapters
from tests.people import Person, new_person

pytestmark = pytest.mark.usefixtures("tables")


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)


def said(answer: object) -> httpx2.Response:
    choice = {"finish_reason": "stop", "message": {"content": json.dumps(answer)}}
    usage = {"prompt_tokens": 250, "completion_tokens": 5}
    return httpx2.Response(200, json={"choices": [choice], "usage": usage})


def find(words: str, answer: httpx2.Response | Exception) -> tuple[str, int]:
    """The chapter, and how often Sarvam was asked."""
    asked = 0

    def handler(_: httpx2.Request) -> httpx2.Response:
        nonlocal asked
        asked += 1
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def ask() -> str:
        client = Sarvam("key", transport=httpx2.MockTransport(handler))
        try:
            return await chapters.find(client, words)
        finally:
            await client.close()

    return asyncio.run(ask()), asked


@pytest.mark.parametrize(
    "words",
    [
        "I finished chapter four.",
        "On CH. 4 now",
        "मैंने चौथा अध्याय पढ़ा।",
        "मी चौथा चॅप्टर वाचला.",
        "আজ চতুর্থ অধ্যায় পড়লাম।",
        "আজ চতুর্থ অধ্যায় পড়লাম।",
        "ਅੱਜ ਚੌਥਾ ਅਧਿਆਇ ਪੜ੍ਹਿਆ।",
        "આજે ચોથું પ્રકરણ વાંચ્યું.",
        "ଆଜି ଚତୁର୍ଥ ଅଧ୍ୟାୟ ପଢ଼ିଲି।",
        "இன்னைக்கு நாலாவது அத்தியாயம் படிச்சேன்.",
        "ఈ రోజు నాలుగో అధ్యాయం చదివాను.",
        "ಇವತ್ತು ನಾಲ್ಕನೇ ಅಧ್ಯಾಯ ಓದಿದೆ.",
        "ഇന്ന് നാലാം അധ്യായം വായിച്ചു.",
        "aaj chautha adhyay padha",
        "innaiku naalaavadhu athiyayam padichen",
    ],
)
def test_it_is_found_in_every_language(words: str) -> None:
    assert find(words, said({"chapter": 4})) == ("4", 1)


@pytest.mark.parametrize(
    "words", ["He lied to her.", "वो चुप हो गई।", "She has four children.", "Each page hurts."]
)
def test_nothing_is_asked_if_nobody_said_the_word(words: str) -> None:
    assert find(words, said({"chapter": 4})) == ("", 0)


@pytest.mark.parametrize("answer", [None, 0, -3, 201, 12000])
def test_no_chapter_or_a_strange_one_is_left_empty(answer: int | None) -> None:
    assert find("This chapter was slow.", said({"chapter": answer}))[0] == ""


@pytest.mark.parametrize(
    "problem",
    [
        httpx2.Response(500, json={"error": {"code": "internal_server_error"}}),
        httpx2.ReadTimeout("slow"),
        said({"chapter": "four"}),
        said({}),
    ],
)
def test_a_problem_never_loses_the_entry(problem: httpx2.Response | Exception) -> None:
    assert find("I finished chapter four.", problem)[0] == ""


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def hana(client: TestClient) -> Person:
    app.state.sarvam = create_fake_sarvam()
    return new_person(client, "Hana")


def write(hana: Person, words: str, **data: str) -> str:
    book = hana.ask("POST", "/books", title="Godan", author="Premchand").json()["id"]
    response = hana.client.post(
        f"/v1/books/{book}/entries",
        headers=hana.headers,
        data={"text": words, "client_id": str(uuid4())} | data,
    )
    assert response.status_code == 201
    chapter: str = response.json()["chapter"]
    return chapter


def test_the_entry_and_the_book_know_it(hana: Person) -> None:
    assert write(hana, "I finished chapter 4. He lied.") == "4"
    # Saying nothing about it later does not take it away from the book
    assert write(hana, "She left.") == ""

    [book] = hana.ask("GET", "/books").json()
    assert book["last_chapter"] == "4"


def test_the_recap_says_it(hana: Person) -> None:
    write(hana, "I finished chapter 4. He lied.")
    [book] = hana.ask("GET", "/books").json()

    recap = hana.ask("POST", f"/books/{book['id']}/recaps", scope="recent").json()

    assert "chapter 4" in recap["text_shown"]


def test_a_chapter_from_the_app_comes_first(hana: Person) -> None:
    assert write(hana, "I finished chapter 4.", chapter="Prologue") == "Prologue"


def test_it_can_be_corrected(hana: Person) -> None:
    write(hana, "I finished chapter 4.")
    [book] = hana.ask("GET", "/books").json()
    [entry] = hana.ask("GET", f"/books/{book['id']}/entries").json()

    for chapter in ("5", ""):
        changed = hana.ask("PATCH", f"/entries/{entry['id']}", chapter=chapter)
        assert changed.json()["chapter"] == chapter
