"""What a book says about someone's thoughts. Help, and never a grade."""

import asyncio
import json
import subprocess
from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient

from app.clients import sarvam
from app.clients.fake_sarvam import PAGE, create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.main import app
from app.services import checks, ideas, photos
from app.services.checks import Matches, Speaks, language_of
from app.services.limits import CheckLimits, PhotoLimits
from scripts import check_samples
from tests.people import Person, error, new_person, run

pytestmark = pytest.mark.usefixtures("tables")

HABITS = {"title": "Atomic Habits", "author": "James Clear"}
IDEAS = [one.what for one in ideas.LISTS["atomichabits"].ideas]
NOTHING: dict[str, Any] = {
    "got": [],
    "look_again": None,
    "also": [],
    "question": None,
    "about": None,
}


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)
    monkeypatch.setattr(sarvam, "PAGE_CHECK_SECONDS", 0)
    run("DELETE FROM photo_use")
    with TestClient(app) as test_client:
        yield test_client
    run("DELETE FROM photo_use")


@pytest.fixture
def hana(client: TestClient) -> Person:
    app.state.sarvam = create_fake_sarvam()
    return new_person(client, "Hana")


def add(hana: Person, title: str = "A book", author: str = "Someone") -> str:
    book: str = hana.ask("POST", "/books", title=title, author=author).json()["id"]
    return book


def tell(hana: Person, book: str, words: str) -> Any:
    response = hana.client.post(
        f"/v1/books/{book}/entries",
        headers=hana.headers,
        data={"text": words, "client_id": str(uuid4())},
    )
    assert response.status_code == 201, response.text
    return response.json()


def check(hana: Person, book: str, entry: Any = None) -> httpx2.Response:
    return hana.client.post(
        f"/v1/books/{book}/checks",
        headers=hana.headers,
        json={"entry_id": entry["id"]} if entry else {},
    )


def picture(kind: str = "mjpeg", *extra: str) -> bytes:
    made = subprocess.run(
        [
            *("ffmpeg", "-loglevel", "quiet", "-f", "lavfi", "-i", "color=white:s=640x900"),
            *("-frames:v", "1", *extra, "-f", kind, "pipe:1"),
        ],
        stdout=subprocess.PIPE,
        check=True,
    )
    return made.stdout


def send(hana: Person, book: str, photo: bytes, **form: str) -> httpx2.Response:
    return hana.client.post(
        f"/v1/books/{book}/checks/photo",
        headers=hana.headers,
        files={"photo": ("page.jpg", photo, "image/jpeg")},
        data=form,
    )


def far(hana: Person, entry: Any, percent: int) -> None:
    assert hana.ask("PATCH", f"/entries/{entry['id']}", percent=percent).status_code == 200


# Our own lists


def test_every_list_is_short_and_in_order() -> None:
    for title, book in ideas.LISTS.items():
        percents = [one.percent for one in book.ideas]
        assert percents == sorted(percents), title
        assert 3 <= len(book.ideas) <= 10, title
        for one in book.ideas:
            assert 1 <= one.percent <= 100
            # Our questions put quotes around it, and a full stop would end up inside them
            assert len(one.what) <= 130 and '"' not in one.what and not one.what.endswith(".")


def test_a_list_needs_the_right_author() -> None:
    assert ideas.find_list("atomic habits", "Clear")
    assert ideas.find_list("Atomic Habits", "")
    assert ideas.find_list("Atomic Habits", "Someone Else") is None
    assert ideas.find_list("Godan", "Premchand") is None


def test_it_says_what_they_got(hana: Person) -> None:
    book = add(hana, **HABITS)
    entry = tell(hana, book, f"{IDEAS[3]}. {IDEAS[0]}.")

    found = check(hana, book, entry).json()

    # In the order of the book. We do not know how far they are, so nothing they may not have read
    assert found == NOTHING | {
        "kind": "ideas",
        "got": [IDEAS[0], IDEAS[3]],
        "about_entry_id": None,
        "photos_left": 3,
    }


def test_it_adds_one_idea_from_the_part_they_have_read(hana: Person) -> None:
    book = add(hana, **HABITS)
    entry = tell(hana, book, f"{IDEAS[0]}.")
    far(hana, entry, 31)

    found = check(hana, book, entry).json()

    assert (found["got"], found["also"]) == ([IDEAS[0]], [IDEAS[4]])


def test_it_never_adds_what_they_said_before(hana: Person) -> None:
    book = add(hana, **HABITS)
    tell(hana, book, f"{IDEAS[4]}.")
    entry = tell(hana, book, f"{IDEAS[0]}.")
    far(hana, entry, 31)

    assert check(hana, book, entry).json()["also"] == [IDEAS[3]]


def test_the_other_way_round_is_one_thing_to_look_at_again(hana: Person) -> None:
    book = add(hana, **HABITS)
    entry = tell(hana, book, f"It is not true that {IDEAS[7]}.")
    far(hana, entry, 90)

    found = check(hana, book, entry).json()

    assert (found["got"], found["look_again"], found["also"]) == ([], IDEAS[7], [])


@pytest.mark.parametrize(
    ("told", "reverse", "own_view", "got", "look_again"),
    [
        (0.8, 0.1, 0.1, [0], None),
        (0.6, 0.1, 0.1, [], None),
        (0.1, 0.9, 0.1, [], 0),
        # An opinion is never wrong
        (0.1, 0.9, 0.9, [], None),
        # A story of their own only looks like the idea. But they can use an idea in their life
        (0.89, 0.1, 0.9, [], None),
        (0.95, 0.1, 0.9, [0], None),
        # It cannot be both
        (0.9, 0.7, 0.1, [], None),
    ],
)
def test_when_we_are_sure(
    told: float, reverse: float, own_view: float, got: list[int], look_again: int | None
) -> None:
    def answer(_: httpx2.Request) -> httpx2.Response:
        answers = {str(n): {"noul": one} for n, one in enumerate((told, reverse, own_view))}
        return httpx2.Response(200, json={"answers": answers, "usage": {"input_tokens": 9}})

    async def match() -> Matches:
        real = Sarvam("key", transport=httpx2.MockTransport(answer))
        try:
            return await checks.match(real, ["Rest is a part of learning"], "Their words", "")
        finally:
            await real.close()

    found = asyncio.run(match())

    assert (found.got, found.look_again) == (got, look_again)


def test_without_an_entry_it_looks_at_everything(hana: Person) -> None:
    book = add(hana, **HABITS)
    tell(hana, book, f"{IDEAS[4]}.")
    tell(hana, book, f"{IDEAS[0]}.")

    assert check(hana, book).json()["got"] == [IDEAS[0], IDEAS[4]]


# A question from their own journal


def test_for_another_book_it_asks_about_an_earlier_entry(hana: Person) -> None:
    book = add(hana)
    before = tell(hana, book, "The old man never says sorry.")
    entry = tell(hana, book, "They moved to the city.")

    found = check(hana, book, entry).json()

    assert found == NOTHING | {
        "kind": "question",
        "question": "Why did this stay with you?",
        "about": "The old man never says sorry.",
        "about_entry_id": before["id"],
        "photos_left": 3,
    }


def test_it_asks_too_if_they_spoke_about_none_of_our_ideas(hana: Person) -> None:
    book = add(hana, **HABITS)
    entry = tell(hana, book, "The cover is blue.")

    found = check(hana, book, entry).json()

    assert (found["kind"], found["about"]) == ("question", "The cover is blue.")


def test_an_empty_journal_has_nothing_to_check(hana: Person) -> None:
    book = add(hana)

    assert check(hana, book).json()["kind"] == "nothing"
    assert send(hana, book, picture()).json()["kind"] == "nothing"


# Who may ask


def test_nobody_can_check_what_is_not_theirs(client: TestClient, hana: Person) -> None:
    other = new_person(client, "Asha")
    book = add(hana)
    entry = tell(hana, book, "The old man never says sorry.")

    assert error(check(other, book)) == (404, "not_found")
    assert error(send(other, book, picture())) == (404, "not_found")
    # Also not an entry of another book
    assert error(check(hana, add(hana, "Another"), entry)) == (404, "not_found")


# When to offer it


def test_an_entry_says_if_it_has_an_idea(hana: Person) -> None:
    book = add(hana)

    assert tell(hana, book, "A habit needs a cue.")["has_idea"] is True
    assert tell(hana, book, "The old man never says sorry.")["has_idea"] is False


# A photo


def test_a_page_is_compared_with_everything_they_said(hana: Person) -> None:
    book = add(hana)
    tell(hana, book, PAGE[1])
    tell(hana, book, "They moved to the city.")

    found = send(hana, book, picture()).json()

    assert found["kind"] == "ideas"
    assert (found["got"], found["also"]) == ([PAGE[1]], [PAGE[0], PAGE[2]])


class PaidSarvam:
    """A Sarvam that costs credits. Remembers what it was asked."""

    def __init__(self, page: str = " ".join(PAGE), status: str = "completed") -> None:
        self.asked: list[str] = []
        self.sent = b""
        self._page = page
        self._status = status
        app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(self._answer))

    def _answer(self, request: httpx2.Request) -> httpx2.Response:
        path = request.url.path
        self.asked.append(path)
        if path.endswith("/parse"):
            self.sent = request.content
            return httpx2.Response(201, json={"job_id": "j1", "status": "pending"})
        if path.endswith("/status"):
            return httpx2.Response(200, json={"status": self._status})
        if path.endswith("/results"):
            blocks = [
                {"text": "Page 12", "layout_tag": "page-number", "reading_order": 1},
                {"text": self._page, "layout_tag": "paragraph", "reading_order": 2},
            ]
            return httpx2.Response(200, json={"documents": [{"pages": [{"blocks": blocks}]}]})
        body = json.loads(request.content)
        if path == "/v2/systemone":
            answers = {number: {"noul": 0.0} for number in body["questions"]}
            return httpx2.Response(200, json={"answers": answers, "usage": {"input_tokens": 9}})
        content = json.dumps({"ideas": PAGE})
        return httpx2.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": content}}],
                "usage": {"prompt_tokens": 9, "completion_tokens": 9},
            },
        )


def journal(hana: Person) -> str:
    book = add(hana)
    tell(hana, book, "They moved to the city.")
    return book


@pytest.mark.parametrize(
    "file",
    [
        b"%PDF-1.7 a whole book",
        b"PK\x03\x04 an ebook, a Word file or a ZIP",
        b"GIF89a",
        b"#EXTM3U\nfile:///etc/passwd",
        b"\xff\xd8\xff but not really a photo",
        b"",
    ],
)
def test_only_photos_reach_sarvam(hana: Person, file: bytes) -> None:
    """Even if the app calls it a photo. Reading other files would use up our credits."""
    book = journal(hana)
    paid = PaidSarvam()

    assert error(send(hana, book, file)) == (422, "photo_unreadable")
    assert paid.asked == []
    assert run("SELECT * FROM photo_use") == []


def test_a_huge_file_is_refused(hana: Person, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(photos, "MAX_BYTES", 100)
    book = journal(hana)
    paid = PaidSarvam()

    assert error(send(hana, book, picture())) == (413, "photo_too_large")
    assert paid.asked == []


@pytest.mark.parametrize("kind", ["mjpeg", "image2pipe"])
def test_sarvam_gets_one_clean_jpeg(hana: Person, kind: str) -> None:
    extra = ("-c:v", "png") if kind == "image2pipe" else ("-metadata", "comment=home")
    book = journal(hana)
    paid = PaidSarvam()

    assert send(hana, book, picture(kind, *extra)).status_code == 200
    assert paid.sent.count(b"\xff\xd8\xff") == 1
    assert b"comment" not in paid.sent
    assert b'name="language"\r\n\r\nen-IN' in paid.sent


def test_a_photo_loses_where_it_was_taken() -> None:
    # A part of a JPEG that phones fill with the place and the time
    photo = picture()
    secret = b"Exif\x00\x00 28.61 N 77.20 E"
    tagged = photo[:2] + b"\xff\xe1" + (len(secret) + 2).to_bytes(2) + secret + photo[2:]

    assert b"28.61" not in photos.tidy(tagged)


def test_a_reader_has_three_photos_a_day(hana: Person) -> None:
    book = journal(hana)
    paid = PaidSarvam()

    left = [send(hana, book, picture()).json()["photos_left"] for _ in range(3)]
    before = len(paid.asked)

    assert left == [2, 1, 0]
    assert error(send(hana, book, picture())) == (429, "daily_limit")
    assert len(paid.asked) == before


def test_photos_are_counted_in_the_database(hana: Person) -> None:
    """In memory, each restart would let everyone spend our credits again."""
    book = journal(hana)
    PaidSarvam()

    send(hana, book, picture())

    query = "SELECT photos FROM photo_use WHERE who = :who"
    assert [row.photos for who in (hana.id, "everyone") for row in run(query, who=who)] == [1, 1]


def test_everyone_together_has_a_limit(client: TestClient, hana: Person) -> None:
    app.state.photo_limits = PhotoLimits(each_reader=3, each_address=9, everyone=1)
    book = journal(hana)
    other = new_person(client, "Asha")
    others = journal(other)
    PaidSarvam()

    assert send(hana, book, picture()).status_code == 200
    assert error(send(other, others, picture())) == (429, "daily_limit")


@pytest.mark.parametrize(
    ("status", "page"), [("failed", " ".join(PAGE)), ("completed", "Page 12"), ("completed", "")]
)
def test_a_page_without_text_says_so(hana: Person, status: str, page: str) -> None:
    book = journal(hana)
    PaidSarvam(page, status)

    assert error(send(hana, book, picture())) == (422, "photo_unreadable")
    # Sarvam has read it, so we may have paid
    assert [row.photos for row in run("SELECT * FROM photo_use WHERE who = 'everyone'")] == [1]


def test_a_photo_is_given_back_if_sarvam_did_nothing(hana: Person) -> None:
    book = journal(hana)

    def no_credits(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(402, json={"error": {"code": "insufficient_quota_error"}})

    app.state.sarvam = Sarvam("key", transport=httpx2.MockTransport(no_credits))

    assert error(send(hana, book, picture())) == (503, "sarvam_unavailable")
    assert [row.photos for row in run("SELECT * FROM photo_use WHERE who = 'everyone'")] == [0]


def test_a_slow_page_does_not_wait_forever(hana: Person, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "PAGE_WAIT_SECONDS", 0.05)
    monkeypatch.setattr(sarvam, "PAGE_CHECK_SECONDS", 0.01)
    book = journal(hana)
    PaidSarvam(status="running")

    assert error(send(hana, book, picture())) == (503, "sarvam_unavailable")


def test_the_app_can_say_the_language_of_the_page(hana: Person) -> None:
    book = journal(hana)
    paid = PaidSarvam()

    send(hana, book, picture(), language="ta-IN")

    assert b'name="language"\r\n\r\nta-IN' in paid.sent
    assert error(send(hana, book, picture(), language="tamil")) == (422, "invalid_input")


def test_a_title_tells_the_language() -> None:
    assert language_of("Atomic Habits") == "en-IN"
    assert language_of("गोदान") == "hi-IN"
    assert language_of("பொன்னியின் செல்வன்") == "ta-IN"


def test_a_page_is_compared_with_their_full_words(hana: Person) -> None:
    """A takeaway left out just what the page was about."""
    book = add(hana)
    entry = tell(hana, book, PAGE[1])
    changed = hana.ask("PATCH", f"/entries/{entry['id']}", takeaways=["Something short."])
    assert changed.status_code == 200

    assert send(hana, book, picture()).json()["got"] == [PAGE[1]]


@pytest.mark.parametrize(
    ("answers", "said"),
    [
        ([{"idea_1_in_Bengali": "1. এক", "idea_2_in_Bengali": "দুই"}], ["এক", "দুই"]),
        # It got stuck, or left one out. Then we ask once more
        ([None, {"idea_1_in_Bengali": "এক", "idea_2_in_Bengali": "দুই"}], ["এক", "দুই"]),
        ([{"idea_1_in_Bengali": ""}, {"idea_1_in_Bengali": "এক"}], ["One", "Two"]),
    ],
)
def test_ideas_come_in_their_language(answers: list[Any], said: list[str]) -> None:
    left = iter(answers)

    def answer(_: httpx2.Request) -> httpx2.Response:
        # Without its end, as if it never stopped
        content = json.dumps(given) if (given := next(left)) else '{"idea_1_in_Bengali": "এক এক'
        return httpx2.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": content}}],
                "usage": {"prompt_tokens": 9, "completion_tokens": 9},
            },
        )

    async def say() -> list[str]:
        real = Sarvam("key", transport=httpx2.MockTransport(answer))
        try:
            return await checks.say(real, ["One", "Two"], Speaks("bn-IN", None))
        finally:
            await real.close()

    assert asyncio.run(say()) == said
    assert list(left) == []


def test_checks_have_a_limit_too(hana: Person) -> None:
    book = journal(hana)
    app.state.check_limits = CheckLimits(each_reader=1)
    PaidSarvam()

    assert check(hana, book).status_code == 200
    assert error(check(hana, book)) == (429, "daily_limit")


def test_the_samples_run(capsys: pytest.CaptureFixture[str]) -> None:
    """With the fake, so this says nothing about how good our questions are."""
    asyncio.run(check_samples.main([]))

    assert "calls, for about" in capsys.readouterr().out
