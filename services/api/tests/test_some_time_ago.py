"""The recap of an old session. What the reader said about that day must not sound like today."""

import asyncio
import json
from datetime import UTC, datetime, timedelta

import httpx2
import pytest

from app.clients.sarvam import Sarvam
from app.repositories.tables import Entry
from app.services import whole_book
from app.services.some_time_ago import RULE, as_seen_today, fits_only_that_day, rule
from tests.test_recaps import FakeSarvam, chat

NOW = datetime(2027, 1, 2, 20, tzinfo=UTC)
GAP = timedelta(hours=3)


def tell(
    *notes: str | tuple[str, ...],
    answer: dict[str, str] | None = None,
    language: str = "en-IN",
    old: bool = True,
) -> tuple[str, FakeSarvam]:
    """One session with an entry for each of these, the oldest first."""
    fake = FakeSarvam(*([chat(json.dumps(answer))] if answer else []))
    entries = [
        Entry(
            takeaways=[note] if isinstance(note, str) else list(note),
            created_at=NOW - timedelta(hours=50, minutes=number),
            mood="neutral",
            chapter="",
            transcript="They said this",
            language=language,
        )
        for number, note in enumerate(reversed(notes))
    ]
    write = whole_book.write_session if old else whole_book.write

    async def ask() -> str:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        try:
            recap = await write(client, entries, language, None, GAP)
        finally:
            await client.close()
        assert recap
        return recap.spoken

    return asyncio.run(ask()), fake


def test_sarvam_tells_what_they_planned_as_past() -> None:
    recap, fake = tell(
        "They meet their friends every day.",
        "I want to try it tomorrow.",
        answer={"note_1_in_English": "You wanted to try it the next day."},
    )

    assert recap == (
        "That time, they meet their friends every day. Then, you wanted to try it the next day."
    )
    # Only the note that needs it, with the rule for it
    [asked] = fake.asked
    assert RULE in asked
    assert "- They meet their friends" not in asked


def test_a_day_that_sarvam_left_is_still_changed() -> None:
    recap, _ = tell(
        "It was slow.",
        "I want to try it tomorrow.",
        answer={"note_1_in_English": "You want to try it tomorrow."},
    )

    assert recap == "That time, it was slow. Then, you want to try it the next day."


def test_hindi_too() -> None:
    recap, fake = tell(
        "शुरुआत थोड़ी slow थी।",
        "कहानी अब तेज़ हो गई है।",
        answer={"note_1_in_Hindi": "कहानी अब तेज़ हो गई थी।"},
        language="hi-IN",
    )

    assert recap == "उस बार, शुरुआत थोड़ी slow थी। फिर, कहानी तब तेज़ हो गई थी।"
    assert rule("hi-IN") in fake.asked[0]
    assert "था" in rule("hi-IN")


def test_now_is_left_out() -> None:
    """Told to say "by then", it wrote "after that, you did not trust her brother by then"."""
    assert "by then" not in RULE
    assert 'Leave out "now"' in RULE


def test_a_question_stays_as_they_asked_it() -> None:
    """We say before it that it was their question, so these are their words."""
    recap, fake = tell(("It was slow.", "Will I finish it tomorrow?"))

    assert recap.endswith("left with a question, Will you finish it tomorrow?")
    assert fake.asked == []


def test_notes_that_are_right_any_day_cost_nothing() -> None:
    recap, fake = tell("It was slow.", "I cried when he left.")

    assert recap == "That time, it was slow. Then, you cried when he left."
    assert fake.asked == []


def test_the_other_languages_get_the_rule_too() -> None:
    _, fake = tell("கதை மெதுவா இருந்துச்சு.", language="ta-IN")

    assert RULE in fake.asked[0]


def test_the_whole_book_is_told_as_before() -> None:
    recap, fake = tell("It was slow.", "I want to try it tomorrow.", old=False)

    assert recap == "At first, it was slow. Then, you want to try it tomorrow."
    assert fake.asked == []


@pytest.mark.parametrize(
    ("note", "language", "only_that_day"),
    [
        ("I took my guitar out today.", "en-IN", True),
        ("Now I understand the father.", "en-IN", True),
        ("I don't trust her brother.", "en-IN", True),
        ("I\u2019m scared for the girl.", "en-IN", True),
        ("I really want to go there.", "en-IN", True),
        ("I do not fully buy the maths.", "en-IN", True),
        ("I did not trust him.", "en-IN", False),
        ("He wants to leave.", "en-IN", False),
        ("She writes to him now and then.", "en-IN", False),
        ("I know him", "en-IN", True),
        ("मुझे पड़ोसी पे शक है।", "hi-IN", True),
        ("आज मैंने तीन chapter पढ़े।", "hi-IN", True),
        ("Main ending tomorrow पढ़ूँगा।", "hi-IN", True),
        ("मुझे रोना आ गया था।", "hi-IN", False),
        ("राजा अकेला है।", "hi-IN", False),
        # Not "अब" inside another word
        ("अबला की कहानी थी।", "hi-IN", False),
        ("இன்னைக்கு படிச்சேன்.", "ta-IN", False),
    ],
)
def test_what_fits_only_that_day(note: str, language: str, only_that_day: bool) -> None:
    assert fits_only_that_day(note, language) == only_that_day


@pytest.mark.parametrize(
    ("words", "language", "told"),
    [
        ("Tomorrow you start part two.", "en-IN", "The next day you start part two."),
        ("You liked today's chapter.", "en-IN", "You liked that day's chapter."),
        ("आज आपने तीन chapter पढ़े।", "hi-IN", "उस दिन आपने तीन chapter पढ़े।"),
        # It can be yesterday or tomorrow, so we do not guess
        ("आपने कल पढ़ा।", "hi-IN", "आपने कल पढ़ा।"),
        ("இன்னைக்கு படிச்சீங்க.", "ta-IN", "இன்னைக்கு படிச்சீங்க."),
    ],
)
def test_days_seen_from_today(words: str, language: str, told: str) -> None:
    assert as_seen_today(words, language) == told
