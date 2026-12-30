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
from app.services import recaps, whole_book
from app.services.first_person import (
    MY_AND_YOUR,
    NEEDS_SARVAM,
    SAME_SENTENCE,
    still_says_i,
    to_you,
    told_to_you,
    without_i,
)
from app.services.recaps import Recap
from app.services.takeaways import LANGUAGES
from app.services.voices import letters_in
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
            notes = [{"note": n, "about": "book", "kind": "event"} for n in self._takeaways]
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


def test_a_new_journal_is_a_session_of_its_own() -> None:
    """Also minutes after the last one, or "last time" played the whole evening."""
    entries = [
        entry("Newest"),
        entry("New journal", hours_ago=0.2, new_session=True),
        entry("Before that", hours_ago=0.4),
    ]

    assert recaps.sessions(entries, GAP) == [entries[:2], entries[2:]]
    assert FakeSarvam().write(*entries) == "Last time, note_1_in_English. Newest."


def test_there_is_one_part_for_each_note() -> None:
    fake = FakeSarvam()

    recap = fake.write(entry("We second", "We third"), entry("First", hours_ago=1))

    assert recap == "Last time, note_1_in_English. note_2_in_English. note_3_in_English."
    [asked] = fake.asked
    # In the order they were said
    assert "- First\n- We second\n- We third\n" in asked


def test_each_sentence_has_its_own_part() -> None:
    """With room for more in one part, Sarvam made things up, or lost the last ones."""
    fake = FakeSarvam()

    fake.write(entry("It scared us", "He lied. I knew it!"))

    assert "- It scared us\n- He lied.\n- I knew it!\n" in fake.asked[0]
    patterns = [part["pattern"] for name, part in fake.shapes[0].items() if "note" in name]
    for one in patterns:
        assert re.search(one, "It scared you.")
        assert not re.search(one, "It scared you. You wondered why.")
        assert not re.search(one, 'It "scared" you.')


def test_a_short_word_with_a_dot_is_not_a_sentence() -> None:
    assert recaps.split("I met Dr. Rao. He lied. No!") == ["I met Dr. Rao.", "He lied.", "No!"]
    assert recaps.split("No dot") == ["No dot"]


@pytest.mark.parametrize(
    "words",
    [
        "Last time, in chapter 4, you laughed.",
        "you laughed.",
        "You laughed.",
        "Last time, you laughed.",
        "you in chapter 4 laughed.",
    ],
)
def test_the_opening_words_are_said_once(words: str) -> None:
    fake = FakeSarvam(chat(json.dumps({"note_1_in_English": words})))

    assert fake.write(entry("I laughed", chapter="4")) == "Last time, in chapter 4, you laughed."


@pytest.mark.parametrize("language", recaps.OPENINGS)
def test_the_chapter_is_said_once_in_every_language(language: str) -> None:
    opening = recaps.OPENINGS[language]
    chapter = opening.chapter.format(4)
    start = f"{opening.last_time}, {chapter}"

    assert recaps.after(start, f"{start}, one {chapter} two.") == f"{start}, one two."
    # Another chapter, or a longer number, stays
    assert "chapter 41" in recaps.after(start, f"one {opening.chapter.format(41)} two.")


def test_last_time_is_said_once() -> None:
    answer = {"note_1": "Last time, Harry found the mirror.", "note_2": "Last time, you felt sad."}
    fake = FakeSarvam(chat(json.dumps(answer)))

    recap = fake.write(entry("Harry found the mirror.", "I felt sad."))

    assert recap == "Last time, Harry found the mirror. You felt sad."


def test_last_time_tells_only_the_last_session() -> None:
    fake = FakeSarvam()

    recap = fake.write(entry("New"), entry("Old", hours_ago=30), entry("Oldest", hours_ago=90))

    assert recap == "Last time, note_1_in_English."
    assert list(fake.shapes[0]) == ["note_1_in_English"]
    assert "Old" not in fake.asked[0]


def test_after_a_session_about_other_things_it_tells_the_one_before() -> None:
    fake = FakeSarvam()

    recap = fake.write(entry(), entry("Old.", hours_ago=30), entry("Oldest.", hours_ago=90))

    assert recap == "Last time, note_1_in_English."
    assert "- Old.\n" in fake.asked[0]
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

    assert recap == f"{opening}note_1_in_English. One."


def test_no_chapter_is_said_if_they_talked_about_two() -> None:
    """It comes before the first note, so it would be wrong for that one."""
    two = [entry("Later", chapter="8"), entry("Sooner", chapter="2", hours_ago=1)]

    assert FakeSarvam().write(*two) == "Last time, note_1_in_English. Later."

    told, _ = journey(*two, entry("Long ago", hours_ago=50))
    assert "chapter" not in told
    # With only that one sitting, each of them has its own sentence, so it is right for both
    told, _ = journey(*two)
    assert told == ("At first, in chapter 2, Sooner. In chapter 8, Later.")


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


def test_a_long_note_keeps_its_ending() -> None:
    fake = FakeSarvam()

    recap = fake.write(
        entry("He stole gold. He wrote a letter. I was afraid. His father cried. So did I.")
    )

    assert recap
    assert recap.endswith("note_5_in_English.")


def test_only_the_newest_notes_that_fit_are_sent() -> None:
    fake = FakeSarvam()

    fake.write(entry("Oldest " + "x" * 200, "Middle " + "x" * 200, "Newest " + "x" * 100))

    sent, only_to_know = fake.asked[0].split("Said just before that")
    assert "Oldest" not in sent
    assert "Oldest" in only_to_know
    assert fake.asked[0].index("Middle") < fake.asked[0].index("Newest")
    assert list(fake.shapes[0]) == ["note_1_in_English", "note_2_in_English"]


def test_one_long_note_is_sent_anyway() -> None:
    fake = FakeSarvam()

    fake.write(entry("x" * 1000))

    assert "x" * 1000 in fake.asked[0]


def test_a_long_one_is_written_again_with_fewer_notes() -> None:
    notes = [f"Our note {n} " + "x" * 90 for n in range(4)]
    long = {f"note_{n}_in_English": "x" * 120 + "." for n in range(1, 5)}
    fake = FakeSarvam(chat(json.dumps(long)))

    recap = fake.write(entry(*notes))

    assert [len(shape) for shape in fake.shapes] == [4, 2]
    assert "must be short" in fake.asked[1]
    # The newest ones stay
    assert "Our note 3" in fake.asked[1]
    assert recap
    assert len(recap) < letters_in(recaps.LONGEST_SECONDS, "en-IN", "tense")


@pytest.mark.parametrize(("language", "times"), [("hi-IN", 1), ("od-IN", 2)])
def test_how_long_it_can_be_depends_on_the_language(language: str, times: int) -> None:
    """The same number of letters takes longer to say in Odia than in Hindi."""
    spoken = LANGUAGES[language]
    long = {f"note_{n}_in_{spoken}": f"{n}" * 100 + "." for n in range(1, 5)}
    fake = FakeSarvam(chat(json.dumps(long)))

    fake.write(entry("One.", "Two.", "Three.", "Four."), language=language)

    assert len(fake.asked) == times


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
    # We can say most English notes ourselves, but not one with two verbs about them
    note = "I cried and was sad." if language == "en-IN" else slip
    recap = fake.write(entry(note), language=language)

    assert recap == f"{recaps.OPENINGS[language].last_time}, {right}"
    assert len(fake.asked) == 2
    [wrong] = NEEDS_SARVAM[language] & set(slip.split())
    assert f"Your last try had {wrong} in it" in fake.asked[1]
    # With every note, because it was not too long
    assert "must be short" not in fake.asked[1]


def test_a_long_one_that_says_i_is_told_about_both() -> None:
    long = {f"note_{n}_in_English": "I cried " + "x" * 120 + "." for n in range(1, 5)}
    fake = FakeSarvam(chat(json.dumps(long)))

    fake.write(entry("We one", "We two", "We three", "We four"))

    assert "must be short" in fake.asked[1]
    assert "Your last try had I in it" in fake.asked[1]


@pytest.mark.parametrize(
    ("language", "said", "told"),
    [
        ("hi-IN", "मुझे भी रोना आ गया।", "आपको भी रोना आ गया।"),
        ("kn-IN", "ನನಗೂ ಅಳು ಬಂತು.", "ನಿಮಗೂ ಅಳು ಬಂತು."),
        ("ta-IN", "அப்பா கோபப்படுவார் என்று நினைத்தேன்.", "அப்பா கோபப்படுவார் என்று நினைத்தீர்கள்."),
        ("en-IN", "It reminded me of my mother.", "It reminded you of your mother."),
        ("od-IN", "ମୁଁ ଭାବିଥିଲି ବାପା ରାଗିବେ।", "ଆପଣ ଭାବିଥିଲେ ବାପା ରାଗିବେ।"),
        # Only whole words
        ("en-IN", "The enemy came home.", "The enemy came home."),
    ],
)
def test_safe_words_are_changed_without_asking_again(language: str, said: str, told: str) -> None:
    assert to_you(said, language) == told

    name = f"note_1_in_{LANGUAGES[language]}"
    fake = FakeSarvam(chat(json.dumps({name: said}, ensure_ascii=False)))

    recap = fake.write(entry("One"), language=language)

    assert recap
    assert told.split()[-1] in recap
    assert len(fake.asked) == 1


def test_i_stays_if_we_do_not_know_the_verb() -> None:
    both = "ମୁଁ ଭାବିଲି। ମୁଁ କାନ୍ଦିଲି।"

    # Half a change would be wrong, so Sarvam has to do it
    assert to_you(both, "od-IN") == "ଆପଣ ଭାବିଲେ। ମୁଁ କାନ୍ଦିଲି।"
    assert still_says_i(to_you(both, "od-IN"), "od-IN") == {"ମୁଁ"}


def test_words_we_change_are_never_left_as_i() -> None:
    for language, words in SAME_SENTENCE.items():
        assert not words.keys() & NEEDS_SARVAM[language]
        assert not still_says_i(" ".join(words.values()), language)


@pytest.mark.parametrize(
    ("language", "mixed", "right"),
    [
        ("hi-IN", "Four desert towns became rich.", "चार desert towns अमीर हो गए।"),
        ("en-IN", "पहले समुद्र सूख गया।", "First, the sea dried up."),
    ],
)
def test_a_recap_in_two_languages_is_written_again(language: str, mixed: str, right: str) -> None:
    first, second = (f"note_{number}_in_{LANGUAGES[language]}" for number in (1, 2))
    fake = FakeSarvam(*(chat(json.dumps({first: "Ok.", second: said})) for said in (mixed, right)))

    recap = fake.write(entry("One.", "We two."), language=language)

    assert recap == f"{recaps.OPENINGS[language].last_time}, Ok. {right}"
    assert f"Write every sentence in {LANGUAGES[language]}" in fake.asked[1]


@pytest.mark.parametrize("fine", ["आपको ending बहुत अच्छी लगी।", "Harry Potter।", "वो रोया। Oh no!"])
def test_english_words_in_a_sentence_are_fine(fine: str) -> None:
    assert not recaps.mixes_languages(fine, "hi-IN")


@pytest.mark.parametrize(
    ("language", "note", "wrong", "told"),
    [
        (
            "en-IN",
            "He wrote to his father.",
            "You wrote to your father.",
            "he wrote to his father.",
        ),
        ("en-IN", "Three things shaped us all.", "You read about it.", "you read about it."),
        ("en-IN", "Sleep cleans it.", "You read that sleep cleans it.", None),
        ("en-IN", "I cried.", "You cried.", "you cried."),
        ("hi-IN", "उन्होंने चिट्ठी लिखी।", "आपने चिट्ठी लिखी।", "उन्होंने चिट्ठी लिखी।"),
        ("hi-IN", "मुझे डर लगा।", "आपको डर लगा।", "आपको डर लगा।"),
        ("ta-IN", "அவர் நேர்மை பிடித்தது.", "உங்களுடைய நேர்மை பிடித்தது.", "அவர் நேர்மை பிடித்தது."),
        ("ta-IN", "எங்க அப்பா அழுதார்.", "உங்க அப்பா அழுதார்.", "உங்க அப்பா அழுதார்."),
        # "You liked it" can be right, although the note has no "I"
        ("ta-IN", "நேர்மை பிடித்தது.", "உங்களுக்கு நேர்மை பிடித்தது.", "உங்களுக்கு நேர்மை பிடித்தது."),
        ("hi-IN", "रोज़ पाँच घंटे सोता हूँ।", "आप पाँच घंटे सोते हैं।", "आप पाँच घंटे सोते हैं।"),
    ],
)
def test_what_others_did_never_becomes_you(
    language: str, note: str, wrong: str, told: str | None
) -> None:
    """Sarvam once said that the reader wrote Gandhi's letter."""
    fake = FakeSarvam(chat(json.dumps({f"note_1_in_{LANGUAGES[language]}": wrong})))

    recap = fake.write(entry(note), language=language)

    told = told or "you read that sleep cleans it."
    assert recap == f"{recaps.OPENINGS[language].last_time}, {told}"


def test_every_language_knows_my_and_your() -> None:
    for language, words in SAME_SENTENCE.items():
        if language in MY_AND_YOUR:
            my, your = MY_AND_YOUR[language]
            assert any(word in your for word in words.values())
            assert all(word.startswith(my) for word in words)


def test_a_note_in_another_language_must_change_its_script() -> None:
    fake = FakeSarvam()

    fake.write(entry("वो चुप हो गई।", "She never came back home."), language="hi-IN")

    same, other = (part["pattern"] for part in fake.shapes[0].values())
    assert re.search(same, "She was quiet.")
    assert re.search(other, "वो घर नहीं आई।")
    assert not re.search(other, "She never came back home.")


@pytest.mark.parametrize(
    ("note", "is_told"),
    [("I liked the last page.", False), ("I wonder if she comes back.", True)],
)
def test_a_question_nobody_asked_is_left_out(note: str, is_told: bool) -> None:
    question = "क्या वो वापस आएगी?"
    answer = {"note_1_in_Hindi": "वो चुप हो गई।", "note_2_in_Hindi": question}
    fake = FakeSarvam(chat(json.dumps(answer)))

    recap = fake.write(entry("वो चुप हो गई।", note), language="hi-IN")

    assert recap == "पिछली बार, वो चुप हो गई।" + (f" {question}" if is_told else "")


def test_a_note_in_another_language_is_marked() -> None:
    fake = FakeSarvam()

    fake.write(entry("वो चुप हो गई।", "She never came back home."), language="hi-IN")

    assert "- वो चुप हो गई।\n- She never came back home. (say this in Hindi)\n" in fake.asked[0]


def test_it_knows_who_is_who_from_everything_they_said() -> None:
    """The takeaway with the name can be gone, and then "he" became "you"."""
    fake = FakeSarvam()

    fake.write(
        entry("He cried.", transcript="Gandhi came home. He cried."),
        entry("Changed.", transcript="What they removed.", edited_at=NOW),
        entry("Old.", transcript="From long ago.", hours_ago=20),
    )

    asked = fake.asked[0]
    assert "Everything they said, so you know who is who:\nGandhi came home. He cried.\n" in asked
    assert "What they removed" not in asked
    assert "From long ago" not in asked


def test_a_long_session_sends_only_the_end_of_what_they_said() -> None:
    fake = FakeSarvam()

    fake.write(entry("One.", transcript="a" * 5000 + " the end"))

    assert "a" * 2000 in fake.asked[0]
    assert "a" * 3001 not in fake.asked[0]
    assert "the end" in fake.asked[0]


def test_a_recap_that_repeats_itself_is_written_again() -> None:
    twice = {"note_1": "He lied and it scared you.", "note_2": "It scared you."}
    once = {"note_1": "He lied.", "note_2": "It scared you, and you wondered why he did it."}
    fake = FakeSarvam(chat(json.dumps(twice)), chat(json.dumps(once)))

    recap = fake.write(entry("We think he lied.", "It scared us."))

    assert recap == "Last time, he lied. It scared you, and you wondered why he did it."


@pytest.mark.parametrize(
    ("first", "second"),
    [
        # They changed places. We put the first one back, and then it was there twice
        ("Last time, you hoped it would be fun.", "The title sounds like Momo."),
        # Both in the first one
        ("You thought the title sounds like Momo and you hoped it will be fun.", "It will be fun."),
        # Something that is not in the notes
        ("The title sounds like Momo.", "This time, you are on the first page."),
    ],
)
def test_short_notes_are_never_mixed_up(first: str, second: str) -> None:
    """All of these came from Sarvam. One recap told the title of the book twice, and no hope."""
    answer = {"note_1_in_English": first, "note_2_in_English": second}
    fake = FakeSarvam(chat(json.dumps(answer)))

    recap = fake.write(entry("The title sounds like Momo.", "I hope it will be fun."))

    assert recap == "Last time, the title sounds like Momo. You hope it will be fun."
    assert len(fake.asked) == 1


def test_two_notes_that_changed_places_are_both_told() -> None:
    """In a language where we cannot say the reader's own words ourselves."""
    answer = {"note_1_in_Tamil": "உங்க அப்பா அழுதார்.", "note_2_in_Tamil": "அவர் நேர்மை பிடித்தது."}
    fake = FakeSarvam(chat(json.dumps(answer)))

    recap = fake.write(entry("அவர் நேர்மை பிடித்தது.", "எங்க அப்பா அழுதார்."), language="ta-IN")

    assert recap == "போன தடவை, உங்க அப்பா அழுதார். அவர் நேர்மை பிடித்தது."


@pytest.mark.parametrize(
    ("language", "notes", "stuck", "told"),
    [
        (
            "en-IN",
            ["The title sounds like Momo.", "I hope it will be fun."],
            "You thought the title sounds like Momo and you hoped it would be fun.",
            "Last time, the title sounds like Momo. You hope it will be fun.",
        ),
        (
            "ta-IN",
            ["அவர் நேர்மை பிடித்தது.", "எனக்கும் அழுகை வந்தது."],
            "அவர் நேர்மை பிடித்தது.",
            "போன தடவை, அவர் நேர்மை பிடித்தது. உங்களுக்கும் அழுகை வந்தது.",
        ),
    ],
)
def test_a_note_that_sarvam_never_wrote_is_told_anyway(
    language: str, notes: list[str], stuck: str, told: str
) -> None:
    """It put both in the first one and then got stuck, two times. Then there was no recap."""
    cut_off = f'{{"note_1_in_{LANGUAGES[language]}":"{stuck}"\n\n'
    fake = FakeSarvam(chat(cut_off))

    assert fake.write(entry(*notes), language=language) == told
    assert len(fake.asked) == 1


def test_in_one_sitting_a_missing_note_is_told_too() -> None:
    fake = FakeSarvam(chat('{"note_1_in_English":"You cried."'))

    async def ask() -> Recap | None:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        said = [entry("He lied."), entry("We cried.", hours_ago=1)]
        try:
            return await whole_book.write(client, said, "en-IN", None, GAP)
        finally:
            await client.close()

    recap = asyncio.run(ask())

    assert recap
    assert recap.spoken == "At first, you cried. Then, he lied."


def test_only_the_first_note_is_said_by_sarvam() -> None:
    """It knows how to go on after "last time". The rest are the reader's own words."""
    answer = {"note_1": "You didn't trust him.", "note_2": "You cried.", "question": "Did he lie?"}
    fake = FakeSarvam(chat(json.dumps(answer)))

    recap = fake.write(
        entry("I don't trust him.", "I miss her.", "Why did he lie? I bet he was sad.")
    )

    assert recap == (
        "Last time, you didn't trust him. You miss her. "
        "And you were left with a question, Why did he lie? You bet he was sad."
    )


def test_a_first_sentence_from_somewhere_else_is_left_out() -> None:
    answer = {"note_1_in_English": "You are on the first page right now."}
    fake = FakeSarvam(chat(json.dumps(answer)))

    assert fake.write(entry("I hope it will be fun.")) == "Last time, you hope it will be fun."


def test_a_recap_that_still_says_i_is_better_than_none() -> None:
    """In English we change the last ones ourselves. In Hindi, the verb would have to change too."""
    slip = chat(json.dumps({"note_1_in_Hindi": "मैं रोया।"}))

    recap = FakeSarvam(slip, slip).write(entry("एक"), language="hi-IN")

    assert recap == "पिछली बार, मैं रोया।"


def test_every_language_has_its_own_words() -> None:
    assert set(recaps.OPENINGS) == set(SAME_SENTENCE) == set(NEEDS_SARVAM) == set(LANGUAGES)
    for language, spoken in LANGUAGES.items():
        fake = FakeSarvam()
        recap = fake.write(entry("One", "Our why?", chapter="4"), language=language)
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

    assert recap == Recap(spoken=SPOKEN, shown=SHOWN, mood="tense")
    [asked] = fake.rewrites
    assert SPOKEN in asked


@pytest.mark.parametrize("script", [None, "native"])
def test_others_see_what_they_hear(script: str | None) -> None:
    fake = in_hindi()

    recap = fake.write_both(entry("मुझे डर लगा।"), language="hi-IN", script=script)

    assert recap == Recap(spoken=SPOKEN, shown=SPOKEN, mood="tense")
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

    assert recap == Recap(spoken=SPOKEN, shown=SPOKEN, mood="tense")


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
        "Last time, in chapter 4, you liked it. And you were left with a question, Who did it?"
    )


def test_the_samples_run(capsys: pytest.CaptureFixture[str]) -> None:
    """With the fake, so this says nothing about how good the prompt is."""
    asyncio.run(recap_samples.main())

    printed = capsys.readouterr().out
    assert {journal.language for journal in recap_samples.JOURNALS} == set(LANGUAGES)
    assert "fake Sarvam" in printed


def journey(*sessions: Entry, language: str = "en-IN") -> tuple[str, FakeSarvam]:
    """The recap of a whole book, with the newest session first."""
    fake = FakeSarvam()

    async def ask() -> Recap | None:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        try:
            return await whole_book.write(client, sessions, language, None, GAP)
        finally:
            await client.close()

    recap = asyncio.run(ask())
    return recap.spoken if recap else "", fake


def test_the_whole_book_is_told_from_the_start() -> None:
    recap, fake = journey(
        entry("End", chapter="9"),
        entry("Same chapter", chapter="5", hours_ago=30),
        entry("Middle", chapter="5", hours_ago=60),
        entry("No number", chapter="Prologue", hours_ago=90),
        entry("Start", chapter="1", hours_ago=120),
    )

    assert recap == (
        "At first, in chapter 1, Start. Then, No number. In chapter 5, Middle. "
        "Then, Same chapter. In chapter 9, End."
    )
    # Their own words are right already, so we pay nothing for them
    assert fake.asked == []


def test_the_whole_book_never_says_last_time_in_the_middle() -> None:
    """It is one story, and that broke it."""
    recap, _ = journey(*(entry(f"Note {n}.", hours_ago=n * 30) for n in range(4)))

    assert recap == "At first, Note 3. Then, Note 2. After that, Note 1. Then, Note 0."


def test_only_a_new_session_begins_with_then() -> None:
    """Sarvam once put its own "Then," in the middle of one."""
    told = {"note_1_in_English": "Then, you both liked it."}
    fake = FakeSarvam(chat(json.dumps(told)))

    async def ask() -> Recap | None:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        said = [entry("He lied."), entry("It was slow.", "We both liked it.", hours_ago=30)]
        try:
            return await whole_book.write(client, said, "en-IN", None, GAP)
        finally:
            await client.close()

    recap = asyncio.run(ask())

    assert recap
    assert recap.spoken == "At first, it was slow. You both liked it. Then, he lied."


def test_the_whole_book_ends_on_the_last_open_question() -> None:
    recap, _ = journey(entry("It was sad.", "Who did it?"), entry("Why?", "Slow", hours_ago=30))

    assert recap.endswith("And you were left with a question, Who did it?")
    assert recap.count("question,") == 1


def test_a_short_journey_tells_every_note() -> None:
    recap, _ = journey(entry("A.", "B.", "C."), entry("D.", "E.", hours_ago=30))

    assert recap == "At first, D. E. Then, A. B. C."


def test_one_sitting_is_told_from_its_first_words_to_its_last() -> None:
    recap, fake = journey(
        entry("She came home.", chapter="2"),
        entry("He ran.", "I was afraid.", "It rained", chapter="1", hours_ago=0.5),
        entry("It was slow.", "He lied.", "I liked his mother.", chapter="1", hours_ago=1),
    )

    # Nothing is left out, and none of it was "last time"
    assert recap == (
        "At first, in chapter 1, it was slow. He lied. You liked his mother. "
        "Then, He ran. You were afraid. It rained. In chapter 2, She came home."
    ).replace("He ran", "he ran").replace("She came", "she came")
    # Their own words are right already, so we pay nothing for them
    assert fake.asked == []


def test_one_long_sitting_keeps_the_start_and_the_end() -> None:
    notes = [f"Note {n}." for n in range(30)]

    recap, _ = journey(*(entry(note, hours_ago=n / 100) for n, note in enumerate(notes)))

    assert recap.count("Note") == whole_book.MOST_PARTS
    assert recap.startswith("At first, Note 29.")
    assert recap.endswith("Then, Note 0.")


def test_a_sitting_with_too_much_keeps_what_each_entry_began_with() -> None:
    """The first note says who it is about, and the very last one says how it ended."""
    recap, _ = journey(
        entry("G.", "H.", "J.", "K.", "L.", "M."),
        entry("A.", "B.", "C.", "D.", "E.", "F.", hours_ago=0.5),
    )

    assert recap == "At first, A. B. C. D. Then, G. H. J. K. L. M."


def test_an_opening_word_is_said_once() -> None:
    assert recaps.after("Then", "Then, then she burned it.") == "Then, she burned it."
    assert recaps.after("फिर", "फिर, फिर उसने चिट्ठी जला दी।") == "फिर, उसने चिट्ठी जला दी।"
    # Another word that only starts the same
    assert (
        recaps.after("Then", "Then, thenceforth it was calm.") == "Then, thenceforth it was calm."
    )


def test_one_sitting_never_turns_someone_in_the_book_into_the_reader() -> None:
    wrong = {"note_1_in_English": "You were scared.", "note_2_in_English": "You both liked it."}
    fake = FakeSarvam(chat(json.dumps(wrong)))

    async def ask() -> Recap | None:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        # We would tell both of these ourselves, without the quotation marks
        said = [entry("We liked it."), entry('Mira was "scared".', hours_ago=1)]
        try:
            return await whole_book.write(client, said, "en-IN", None, GAP)
        finally:
            await client.close()

    recap = asyncio.run(ask())

    assert recap
    assert recap.spoken == 'At first, Mira was "scared". Then, you both liked it.'
    # Their own words say who is who
    assert "Everything they said" in fake.asked[0]


@pytest.mark.parametrize(
    ("answers", "right"),
    [
        # The next note in place of its own, as Sarvam did
        (["{stole}", "அப்புறம், {stole}"], ["{honest}", "{stole}"]),
        # The same, but not word for word
        (["அவர் தங்கத்தைத் நீங்கள் திருடினார்.", "{stole}"], ["{honest}", "{stole}"]),
        # Both in the first one
        (["{honest_too} {stole}", "{stole}"], ["{honest}", "{stole}"]),
        # They changed places, so nothing is lost
        (["{stole}", "{honest}"], ["{stole}", "{honest}"]),
        (["{honest}", "{stole}"], ["{honest}", "{stole}"]),
    ],
)
def test_one_sitting_tells_each_note_once(answers: list[str], right: list[str]) -> None:
    words = {
        "honest": "காந்தியின் நேர்மை உங்களுக்கு பிடித்தது.",
        "honest_too": "காந்தியின் நேர்மை உங்களுக்கு பிடித்தது,",
        "stole": "அவர் தங்கத்தைத் திருடினார்.",
    }
    first, second = (answer.format(**words) for answer in answers)
    fake = FakeSarvam(chat(json.dumps({"note_1_in_Tamil": first, "note_2_in_Tamil": second})))

    async def ask() -> Recap | None:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        honest = entry("காந்தியின் நேர்மை எனக்கு பிடித்தது.", hours_ago=1)
        try:
            return await whole_book.write(
                client, [entry(words["stole"]), honest], "ta-IN", None, GAP
            )
        finally:
            await client.close()

    recap = asyncio.run(ask())

    start, end = (words_of.format(**words) for words_of in right)
    assert recap
    assert recap.spoken == f"ஆரம்பத்துல, {start} அப்புறம், {end}"
    # Mended by ourselves, so it costs nothing more
    assert len(fake.asked) == 1


def test_our_own_first_words_do_not_hide_a_repeat() -> None:
    assert recaps.repeats("At first, you thought he left. Then, he left.", "en-IN")
    assert recaps.repeats("शुरुआत में, वो चला गया। फिर, वो चला गया।", "hi-IN")
    assert not recaps.repeats("At first, he left. Then, she stayed.", "en-IN")


def test_a_sentence_in_other_words_keeps_its_place() -> None:
    """One word such as "very" was enough to put another note there, so the ending was lost."""
    told = ["पापा पे बहुत गुस्सा आया।", "अंत पढ़ के मैं बहुत रोया।"]
    written = ["पापा पे बहुत गुस्सा आया।", "आप बहुत रोए।"]

    assert recaps.tell_each_once(told, written, "hi-IN") == written


def test_the_chapter_is_said_once_in_any_script() -> None:
    opening = "chapter 5 में"

    assert recaps.after(opening, "चैप्टर 5 में, वो आ गई।") == "chapter 5 में, वो आ गई।"
    assert recaps.after(opening, "chapter 5 में, वो आ गई।") == "chapter 5 में, वो आ गई।"


def test_the_same_thing_in_nearly_the_same_words_is_a_repeat() -> None:
    """Told "I am a bit like that too" after it, Sarvam once said the note before it again."""
    first = "दुकान वाला Mecca जाना चाहता है पर जाता नहीं, क्योंकि फिर कोई सपना नहीं बचेगा।"
    again = "दुकान वाले को Mecca जाना है पर वह जाता नहीं, क्योंकि फिर कोई सपना नहीं बचेगा।"

    assert recaps.repeats(f"{first} {again}", "hi-IN")
    assert not recaps.repeats(
        "Hassan and Ali left in the rain. It made you sad to see Hassan and Ali leave in the rain.",
        "en-IN",
    )


def test_one_sitting_ends_on_its_open_question() -> None:
    recap, _ = journey(entry("It was slow.", "Who did it?"), entry("He lied.", hours_ago=1))

    assert recap == (
        "At first, he lied. Then, it was slow. And you were left with a question, Who did it?"
    )


def test_in_one_sitting_sarvam_writes_only_what_we_cannot() -> None:
    recap, fake = journey(entry("We cried.", "Who did it?"), entry("He lied.", hours_ago=1))

    assert recap == (
        "At first, he lied. Then, note_1_in_English. And you were left with a question, Who did it?"
    )
    # Not the notes that are right already, but it sees all their words, so it knows who is who
    [asked] = fake.asked
    assert "Notes from last time:\n- We cried.\n\n" in asked
    assert "Note for question" not in asked
    assert "Everything they said" in asked
    assert asked.endswith("Opening words:\nnote_1: Then,")


def test_sarvam_also_writes_a_question_that_we_cannot() -> None:
    recap, fake = journey(entry("It was slow.", "Did we miss a clue?"), entry("He lied."))

    assert recap.endswith("And you were left with a question, question_in_English.")
    [asked] = fake.asked
    assert "Notes from last time" not in asked
    assert "Note for question:\n- Did we miss a clue?\n" in asked


@pytest.mark.parametrize(
    ("language", "note", "told"),
    [
        ("en-IN", "I love how honest Gandhi was.", "You love how honest Gandhi was."),
        ("en-IN", "I still am angry, and it scared me", "You still are angry, and it scared you."),
        ("en-IN", "I wasn't sure.", "You weren't sure."),
        ("en-IN", "He told his mother about it.", "He told his mother about it."),
        # The second verb would have to change too
        ("en-IN", "I cried and was angry.", None),
        ("en-IN", "We cried.", None),
        # "I" is not the reader here
        ("en-IN", 'He said "I will come".', None),
        ("hi-IN", "मुझे भी रोना आ गया।", "आपको भी रोना आ गया।"),
        ("hi-IN", "राजू ने झूठ बोला", "राजू ने झूठ बोला।"),
        ("hi-IN", "मैं रोया।", None),
        ("hi-IN", "mujhe pasand aaya", None),
        # We do not know every word for "I" in these yet
        ("ta-IN", "எனக்கும் அழுகை வந்தது.", None),
    ],
)
def test_we_say_a_note_ourselves_only_if_we_are_sure(
    language: str, note: str, told: str | None
) -> None:
    assert told_to_you(note, language) == told


def test_a_long_journey_keeps_the_start_and_the_end() -> None:
    sessions = [
        entry(f"Session {n}.", f"More of {n}.", hours_ago=n * 24, transcript="") for n in range(30)
    ]

    recap, _ = journey(*sessions)

    assert recap.count("Session") + recap.count("More") == whole_book.MOST_PARTS
    assert recap.startswith("At first, Session 29. Then, ")
    assert recap.endswith("More of 0.")
    # Never the same word two times in a row
    assert not re.search(r"(Then|After that), [^.]+\. \1, ", recap)


def test_a_whole_book_that_is_too_long_is_written_again() -> None:
    long = {f"note_{n}_in_English": f"{n}" * 100 + "." for n in range(1, 11)}
    fake = FakeSarvam(chat(json.dumps(long)))
    entries = [entry(f"We read {n}", hours_ago=n * 24) for n in range(12)]

    async def ask() -> Recap | None:
        client = Sarvam("key", transport=httpx2.MockTransport(fake.answer))
        try:
            return await whole_book.write(client, entries, "en-IN", None, GAP)
        finally:
            await client.close()

    recap = asyncio.run(ask())

    assert [len(shape) for shape in fake.shapes] == [10, 7]
    assert recap
    assert len(recap.spoken) < letters_in(whole_book.LONGEST_SECONDS, "en-IN", "tense")


def test_every_language_can_tell_a_whole_book() -> None:
    for language in LANGUAGES:
        recap, _ = journey(
            entry("d", chapter="3"),
            entry("c", hours_ago=10),
            entry("b", hours_ago=30),
            entry("a", hours_ago=60),
            language=language,
        )
        words = recaps.OPENINGS[language]
        assert recap.startswith(f"{words.start}, ")
        assert f" {words.then}, " in recap
        assert f" {words.after_that}, " in recap
        assert words.last_time not in recap


def test_the_instructions_are_complete() -> None:
    assert "Use only what is in the notes" in recaps.INSTRUCTIONS
    assert "Like a kind friend" in recaps.INSTRUCTIONS
    assert "note_1, note_2 and so on" in recaps.INSTRUCTIONS
    assert "{" not in recaps.INSTRUCTIONS


def test_a_recap_in_english_never_says_i_in_the_end() -> None:
    stubborn = {"note_1_in_English": "I love how honest he was.", "note_2_in_English": "I'm sad."}
    fake = FakeSarvam(*[chat(json.dumps(stubborn))] * 2)

    recap = fake.write(entry("We love how honest he was.", "We're sad."))

    assert recap == "Last time, you love how honest he was. You're sad."
    assert len(fake.asked) == 2


@pytest.mark.parametrize(
    ("said", "told"),
    [
        ("I would have kept it.", "You would have kept it."),
        ("She left, and I was angry.", "She left, and you were angry."),
        ("I am tired. I\u2019ve read it twice.", "You are tired. You\u2019ve read it twice."),
        ("It is about World War I.", "It is about World War I."),
        ("He lied.", "He lied."),
    ],
)
def test_i_becomes_you_in_english(said: str, told: str) -> None:
    assert without_i(said, "en-IN") == told
