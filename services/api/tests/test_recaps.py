import asyncio
import json
import re
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2
import pytest

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.repositories.tables import Entry
from app.services import recaps
from app.services.recaps import Recap
from app.services.takeaways import LANGUAGES
from scripts import recap_samples

NOW = datetime(2026, 12, 27, 20, tzinfo=UTC)
GAP = timedelta(hours=3)

type Shape = dict[str, dict[str, str]]


def entry(*takeaways: str, hours_ago: float = 0, **values: Any) -> Entry:
    known = {"mood": "tense", "chapter": "", "transcript": "They said this", "language": "en-IN"}
    created_at = NOW - timedelta(hours=hours_ago)
    return Entry(takeaways=list(takeaways), created_at=created_at, **(known | values))


def chat(content: str) -> httpx2.Response:
    message = {"content": content}
    return httpx2.Response(
        200,
        json={
            "choices": [{"finish_reason": "stop", "message": message}],
            "usage": {"prompt_tokens": 400, "completion_tokens": 50},
        },
    )


class FakeSarvam:
    """Fills in each part it is asked for. Or gives these answers first, in order."""

    def __init__(
        self,
        *answers: httpx2.Response,
        takeaways: Sequence[str] = (),
        rewritten: httpx2.Response | None = None,
    ) -> None:
        self._answers = list(answers)
        self._takeaways = takeaways
        self._rewritten = rewritten
        self.rewrites: list[str] = []
        self.asked: list[str] = []
        self.shapes: list[Shape] = []

    def answer(self, request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        wanted = body["response_format"]["json_schema"]
        if wanted["name"] == "takeaways":
            notes = [{"note": n, "about": "book", "goes_on": False} for n in self._takeaways]
            return chat(json.dumps({"mood": "sad", "notes": notes}))
        if wanted["name"] == "script":
            self.rewrites.append(body["messages"][1]["content"])
            assert self._rewritten
            return self._rewritten
        self.asked.append(body["messages"][1]["content"])
        self.shapes.append(wanted["schema"]["properties"])
        if self._answers:
            return self._answers.pop(0)
        return chat(json.dumps({name: f"{name}." for name in self.shapes[-1]}))

    def write(self, *entries: Entry, language: str = "en-IN") -> str | None:
        """Only the words to speak."""
        recap = self.write_both(*entries, language=language)
        return recap.spoken if recap else None

    def write_both(self, *entries: Entry, language: str, script: str | None = None) -> Recap | None:
        async def ask() -> Recap | None:
            client = Sarvam("key", transport=httpx2.MockTransport(self.answer))
            try:
                return await recaps.write(client, entries, language, script, GAP)
            finally:
                await client.close()

        return asyncio.run(ask())


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)


def test_entries_close_together_are_one_session() -> None:
    entries = [entry(hours_ago=hours) for hours in (0, 3, 6, 9.1, 30)]

    grouped = recaps.sessions(entries, GAP)

    # Each is at most 3 hours after the one before, even if the whole session is longer
    assert grouped == [entries[:3], entries[3:4], entries[4:]]
    assert recaps.sessions([], GAP) == []


def test_there_is_one_part_for_each_note() -> None:
    fake = FakeSarvam()

    recap = fake.write(entry("Second", "Third"), entry("First", hours_ago=1))

    assert recap == "Last time, note_1_in_English. note_2_in_English. note_3_in_English."
    [asked] = fake.asked
    # In the order they were said
    assert "- First\n- Second\n- Third\n" in asked


def test_a_part_has_no_more_sentences_than_its_note() -> None:
    """With room for more, Sarvam made things up."""
    fake = FakeSarvam()

    fake.write(entry("It scared me", "He lied. I knew it!"))

    one, two = (part["pattern"] for part in fake.shapes[0].values())
    assert re.search(one, "It scared you.")
    assert not re.search(one, "It scared you. You wondered why.")
    assert re.search(two, "He lied. You knew it.")
    assert not re.search(two, "He lied. You knew it. You were angry.")
    assert not re.search(one, 'It "scared" you.')


@pytest.mark.parametrize(
    "words",
    [
        "Last time, in chapter 4, you laughed.",
        "you laughed.",
        "You laughed.",
        "Last time, you laughed.",
    ],
)
def test_the_opening_words_are_said_once(words: str) -> None:
    fake = FakeSarvam(chat(json.dumps({"note_1_in_English": words})))

    assert fake.write(entry("I laughed", chapter="4")) == "Last time, in chapter 4, you laughed."


def test_the_session_before_gets_one_sentence() -> None:
    fake = FakeSarvam()

    recap = fake.write(entry("New"), entry("Old", hours_ago=30), entry("Oldest", hours_ago=90))

    assert recap == "Earlier, earlier_in_English. Last time, note_1_in_English."
    assert list(fake.shapes[0]) == ["earlier_in_English", "note_1_in_English"]
    assert "- Old\n" in fake.asked[0]
    assert "Oldest" not in fake.asked[0]


def test_it_ends_on_a_question_only_if_they_asked_one() -> None:
    fake = FakeSarvam()

    fake.write(entry("Who did it?", "Why did he lie? I bet he was scared.", "It was sad."))
    fake.write(entry("It was sad."))
    fake.write(entry("Who did it?"))

    asked, without, only = fake.shapes
    assert list(asked) == ["note_1_in_English", "note_2_in_English", "question_in_English"]
    assert "Note for question:\n- Why did he lie? I bet he was scared.\n" in fake.asked[0]
    assert list(without) == ["note_1_in_English"]
    # Then it is the whole recap
    assert list(only) == ["note_1_in_English"]


@pytest.mark.parametrize(
    ("chapter", "opening"),
    [
        ("4", "Last time, in chapter 4, "),
        ("", "Last time, "),
        ("Prologue", "Last time, "),
        ("Pages 4-10", "Last time, "),
    ],
)
def test_the_chapter_is_said_if_it_is_a_number(chapter: str, opening: str) -> None:
    recap = FakeSarvam().write(entry("One"), entry("Two", chapter=chapter, hours_ago=1))

    assert recap == f"{opening}note_1_in_English. note_2_in_English."


def test_the_mood_only_changes_how_it_sounds() -> None:
    fake = FakeSarvam()

    fake.write(entry("One", mood="funny"), entry("Two", mood="sad", hours_ago=1))

    # The newest one, and never by name, because Sarvam repeats it
    assert "Tone: light and playful." in fake.asked[0]
    assert "funny" not in fake.asked[0]


def test_without_takeaways_the_full_words_are_tried_again() -> None:
    fake = FakeSarvam(takeaways=["Found in their words"])

    assert fake.write(entry())
    assert "- Found in their words\n" in fake.asked[0]


def test_nothing_about_the_book_gives_no_recap() -> None:
    fake = FakeSarvam()

    assert fake.write(entry()) is None
    assert fake.asked == []


def test_a_session_without_notes_is_skipped() -> None:
    fake = FakeSarvam()

    fake.write(entry(), entry("Old", hours_ago=30))

    assert list(fake.shapes[0]) == ["note_1_in_English"]


def test_takeaways_the_reader_removed_stay_out() -> None:
    fake = FakeSarvam(takeaways=["Something they removed"])

    assert fake.write(entry(edited_at=NOW)) is None


def test_a_long_one_is_written_again_with_fewer_notes() -> None:
    notes = [f"Note {n}" for n in range(8)]
    long = {f"note_{n}_in_English": "x" * 100 + "." for n in range(1, 7)}
    fake = FakeSarvam(chat(json.dumps(long)))

    recap = fake.write(entry(*notes))

    assert [len(shape) for shape in fake.shapes] == [6, 4]
    assert "must be short" in fake.asked[1]
    assert recap
    assert len(recap) < recaps.LONGEST


@pytest.mark.parametrize("answer", ["not JSON", "{}", '{"note_1_in_English": "cut o', "[1]"])
def test_a_broken_answer_is_tried_once_more(answer: str) -> None:
    assert FakeSarvam(chat(answer)).write(entry("One")) == "Last time, note_1_in_English."

    fake = FakeSarvam(chat(answer), chat(answer))
    with pytest.raises(ApiError) as problem:
        fake.write(entry("One"))
    assert problem.value.code == "sarvam_unavailable"
    assert len(fake.asked) == 2


@pytest.mark.parametrize(
    ("language", "slip", "right"),
    [
        ("en-IN", "it was sad, and I cried.", "you cried."),
        ("od-IN", "ଶେଷରେ ମୁଁ କାନ୍ଦି ପକାଇଲି।", "ଶେଷରେ ଆପଣ କାନ୍ଦି ପକାଇଲେ।"),
    ],
)
def test_it_is_written_again_if_it_says_i(language: str, slip: str, right: str) -> None:
    name = f"note_1_in_{LANGUAGES[language]}"
    answers = [chat(json.dumps({name: words}, ensure_ascii=False)) for words in (slip, right)]

    fake = FakeSarvam(*answers)
    recap = fake.write(entry("One"), language=language)

    assert recap == f"{recaps.OPENINGS[language].last_time}, {right}"
    assert len(fake.asked) == 2
    [wrong] = recaps.FIRST_PERSON[language] & set(slip.split())
    assert f"Your last try had {wrong} in it" in fake.asked[1]
    # With every note, because it was not too long
    assert "must be short" not in fake.asked[1]


def test_a_recap_that_still_says_i_is_better_than_none() -> None:
    slip = chat(json.dumps({"note_1_in_English": "I cried."}))

    assert FakeSarvam(slip, slip).write(entry("One")) == "Last time, I cried."


def test_every_language_has_its_own_words() -> None:
    assert set(recaps.OPENINGS) == set(recaps.FIRST_PERSON) == set(LANGUAGES)
    for language, spoken in LANGUAGES.items():
        fake = FakeSarvam()
        recap = fake.write(entry("One", "Why?", chapter="4"), language=language)
        assert f"Write in {spoken}." in fake.asked[0]
        words = recaps.OPENINGS[language]
        assert recap == (
            f"{words.last_time}, {words.chapter.format(4)}, note_1_in_{spoken}. "
            f"{words.question}, question_in_{spoken}."
        )


SPOKEN = "पिछली बार, आपको डर लगा।"
SHOWN = "Pichli baar, aapko darr laga."


def in_hindi(rewritten: httpx2.Response | None = None) -> FakeSarvam:
    recap = json.dumps({"note_1_in_Hindi": "आपको डर लगा।"}, ensure_ascii=False)
    return FakeSarvam(chat(recap), rewritten=rewritten)


def test_a_reader_can_see_english_letters_but_hears_the_real_script() -> None:
    fake = in_hindi(chat(json.dumps({"texts_in_roman_script": [SHOWN]})))

    recap = fake.write_both(entry("मुझे डर लगा।"), language="hi-IN", script="latin")

    assert recap == Recap(spoken=SPOKEN, shown=SHOWN)
    [asked] = fake.rewrites
    assert SPOKEN in asked


@pytest.mark.parametrize("script", [None, "native"])
def test_others_see_what_they_hear(script: str | None) -> None:
    fake = in_hindi()

    recap = fake.write_both(entry("मुझे डर लगा।"), language="hi-IN", script=script)

    assert recap == Recap(spoken=SPOKEN, shown=SPOKEN)
    assert fake.rewrites == []


def test_english_needs_no_second_version() -> None:
    fake = FakeSarvam()

    recap = fake.write_both(entry("One"), language="en-IN", script="latin")

    assert recap
    assert recap.shown == recap.spoken
    assert fake.rewrites == []


def test_if_rewriting_fails_they_see_what_they_hear() -> None:
    fake = in_hindi(httpx2.Response(500))

    recap = fake.write_both(entry("मुझे डर लगा।"), language="hi-IN", script="latin")

    assert recap == Recap(spoken=SPOKEN, shown=SPOKEN)


def test_no_recap_has_no_second_version() -> None:
    fake = FakeSarvam()

    assert fake.write_both(entry(), language="hi-IN", script="latin") is None
    assert fake.rewrites == []


def test_the_style_is_in_the_instructions() -> None:
    assert "Like a kind friend" in recaps.INSTRUCTIONS
    assert "{style}" not in recaps.INSTRUCTIONS


def test_the_free_fake_uses_their_own_notes() -> None:
    async def ask() -> Recap | None:
        fake = create_fake_sarvam()
        said = entry("I liked it.", "Who did it?", chapter="4")
        try:
            return await recaps.write(fake, [said], "en-IN", None, GAP)
        finally:
            await fake.close()

    recap = asyncio.run(ask())

    assert recap
    assert recap.spoken == (
        "Last time, in chapter 4, I liked it. And you were left with a question, Who did it?"
    )


def test_the_samples_run(capsys: pytest.CaptureFixture[str]) -> None:
    """With the fake, so this says nothing about how good the prompt is."""
    asyncio.run(recap_samples.main())

    printed = capsys.readouterr().out
    assert {journal.language for journal in recap_samples.JOURNALS} == set(LANGUAGES)
    assert "fake Sarvam" in printed
