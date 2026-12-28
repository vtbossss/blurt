import asyncio
import json
import logging
from typing import Any

import httpx2
import pytest

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.core import usage
from app.core.settings import FakeAnswer
from app.services import takeaways
from app.services.takeaways import Notes
from scripts import samples

WORDS = "मुझे उसके भाई पे भरोसा नहीं है। ending ने shock कर दिया।"
NOTHING = Notes(takeaways=[], mood="neutral")

type Answer = httpx2.Response | Exception


def chat(content: object, finish_reason: str = "stop") -> httpx2.Response:
    return httpx2.Response(
        200,
        json={
            "choices": [{"finish_reason": finish_reason, "message": {"content": content}}],
            "usage": {"prompt_tokens": 420, "completion_tokens": 60},
        },
    )


def notes(*lines: str, mood: str = "tense", about: str = "book") -> httpx2.Response:
    return chat(json.dumps({"notes": [note(line, about) for line in lines], "mood": mood}))


def note(line: str, about: str = "book", *, kind: str = "event") -> dict[str, object]:
    return {"note_in_Hindi": line, "about": about, "kind": kind}


def kept(
    *lines: dict[str, object], words: str = "a" * 5000, rated: Answer | None = None
) -> list[str]:
    answer = chat(json.dumps({"notes": lines, "mood": "tense"}))
    written, _ = write(answer, words=words, rated=rated)
    return written.takeaways


def ratings(*scores: float) -> httpx2.Response:
    answers = {str(number): {"type": "score", "score": s} for number, s in enumerate(scores)}
    usage = {"input_tokens": 700, "output_tokens": 0}
    return httpx2.Response(200, json={"answers": answers, "usage": usage})


def write(
    *answers: Answer,
    language: str | None = "hi-IN",
    words: str = WORDS,
    rated: Answer | None = None,
) -> tuple[Notes, list[dict[str, Any]]]:
    """Ask a Sarvam that gives these answers in order. Also returns what it was sent.

    If there are too many notes, all of them matter the same, unless `rated` says otherwise.
    """
    sent: list[dict[str, Any]] = []
    left = iter(answers)

    def handler(request: httpx2.Request) -> httpx2.Response:
        body = json.loads(request.content)
        if request.url == "https://api.sarvam.ai/v2/systemone":
            assert body["model"] == "sarvam-prism"
            assert body["state"] == words
            answer = rated or ratings(*[1.0] * len(body["questions"]))
        else:
            assert request.url == "https://api.sarvam.ai/v2/chat/completions"
            sent.append(body)
            answer = next(left)
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def ask() -> Notes:
        client = Sarvam("key", transport=httpx2.MockTransport(handler))
        try:
            return await takeaways.write(client, words, language)
        finally:
            await client.close()

    return asyncio.run(ask()), sent


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)


def test_words_become_takeaways_and_a_mood() -> None:
    written, [asked] = write(notes("मुझे उसके भाई पे भरोसा नहीं है", "ending ने shock कर दिया"))

    assert written.takeaways == ["मुझे उसके भाई पे भरोसा नहीं है", "ending ने shock कर दिया"]
    assert written.mood == "tense"
    assert asked["model"] == "sarvam-105b"
    system, user = asked["messages"]
    assert system == {"role": "system", "content": takeaways.INSTRUCTIONS}
    assert user["content"] == f"Write every note in Hindi. The reader said:\n\n{WORDS}"


def test_reasoning_is_off_because_it_costs_as_much_as_the_answer() -> None:
    _, [asked] = write(notes())

    # It has to be there and empty. Leaving it out turns reasoning on
    assert "reasoning_effort" in asked
    assert asked["reasoning_effort"] is None
    assert asked["max_tokens"] == 2048


def test_the_answer_must_have_our_shape() -> None:
    _, [asked] = write(notes())

    wanted = asked["response_format"]["json_schema"]
    assert wanted["strict"] is True
    assert wanted["schema"]["additionalProperties"] is False
    assert wanted["schema"]["required"] == ["mood", "notes"]
    assert wanted["schema"]["properties"]["notes"]["minItems"] == 1
    assert "tense" in wanted["schema"]["properties"]["mood"]["enum"]


@pytest.mark.parametrize(
    ("language", "name"), [("hi-IN", "note_in_Hindi"), ("ta-IN", "note_in_Tamil"), (None, "note")]
)
def test_the_name_of_a_note_says_its_language(language: str | None, name: str) -> None:
    _, [asked] = write(notes(), language=language)

    shape = asked["response_format"]["json_schema"]["schema"]["$defs"]["Note"]
    assert list(shape["properties"]) == [name, "about", "kind"]
    assert shape["required"] == [name, "about", "kind"]


def test_unrelated_talk_is_left_out() -> None:
    lines = [
        note("The king scared me", "book"),
        note("I miss my grandfather", "reader"),
        note("Traffic was bad", "unrelated"),
    ]
    written, _ = write(chat(json.dumps({"notes": lines, "mood": "tense"})))

    assert written.takeaways == ["The king scared me", "I miss my grandfather"]


@pytest.mark.parametrize(
    ("language", "said", "told"),
    [
        ("en-IN", "The lawyer knew.", "I think the lawyer knew."),
        ("en-IN", "Meera's brother sold it.", "I think Meera's brother sold it."),
        ("en-IN", "Maybe he wrote it.", "Maybe he wrote it."),
        ("en-IN", "Tara might know.", "Tara might know."),
        ("en-IN", "I don't trust him.", "I don't trust him."),
        ("hi-IN", "Kabir को guilt है।", "मुझे लगता है Kabir को guilt है।"),
        ("hi-IN", "शायद उसे पता था।", "शायद उसे पता था।"),
        ("hi-IN", "I think वो झूठ बोल रहा है।", "I think वो झूठ बोल रहा है।"),
        ("hi-IN", "beti ko pata hai", "Mujhe lagta hai beti ko pata hai"),
        ("hi-IN", "Mujhe lagta hai use pata hai", "Mujhe lagta hai use pata hai"),
        # Here we cannot tell, so it stays as it is
        ("ta-IN", "அவனுக்கு தெரியும்.", "அவனுக்கு தெரியும்."),
    ],
)
def test_a_guess_never_sounds_like_a_fact(language: str, said: str, told: str) -> None:
    answer = {"notes": [note(said, kind="guess")], "mood": "tense"}

    written, _ = write(chat(json.dumps(answer)), language=language)

    assert written.takeaways == [told]


def test_only_a_guess_gets_i_think() -> None:
    answer = {"notes": [note("The lawyer knew.")], "mood": "tense"}

    written, _ = write(chat(json.dumps(answer)), language="en-IN")

    assert written.takeaways == ["The lawyer knew."]


def test_the_same_thing_is_kept_once_and_the_longer_one_wins() -> None:
    """People come back to what they said before, and Sarvam then writes it twice."""
    assert kept(
        note("शुरुआत में music और dance discuss की गई।", kind="idea"),
        note("राजा को गाना पसंद था।", kind="idea"),
        note("शुरुआत में 2 चीज़ें discuss की गईं, music और dance।", kind="idea"),
        note("राजा को गाना पसंद था।", kind="idea"),
    ) == ["राजा को गाना पसंद था।", "शुरुआत में 2 चीज़ें discuss की गईं, music और dance।"]


@pytest.mark.parametrize(
    ("one", "other"),
    [
        ("I loved the line about wet books.", "The house smells of wet books."),
        ("She left him.", "She left her job."),
        ("I think her brother sold the ring.", "Will she ever ask her brother?"),
    ],
)
def test_two_different_things_are_both_kept(one: str, other: str) -> None:
    assert kept(note(one), note(other)) == [one, other]


@pytest.mark.parametrize(
    ("said", "most"), [(10, 2), (120, 2), (121, 3), (650, 3), (1300, 4), (1301, 5), (9000, 5)]
)
def test_the_more_they_say_the_more_takeaways_there_can_be(said: int, most: int) -> None:
    written, _ = write(notes(*"abcdefgh"), words="a" * said)

    # If all of them matter the same, how it ended is kept
    assert written.takeaways == list("abcdefgh")[-most:]


SOLD, LOVED, WHY, SLOW = (
    note("He sold the shop in secret."),
    note("I loved his daughter.", kind="feeling"),
    note("Does she know?", kind="question"),
    note("The writing is slow.", kind="feeling"),
)


def test_what_matters_most_is_kept_and_not_only_what_came_last() -> None:
    kept_two = kept(SOLD, LOVED, WHY, SLOW, words="short", rated=ratings(2.8, 2.0, 1.9, 0.9))

    assert kept_two == ["He sold the shop in secret.", "I loved his daughter."]


def test_their_own_question_wins_if_it_matters_nearly_as_much() -> None:
    kept_two = kept(SOLD, LOVED, WHY, SLOW, words="short", rated=ratings(2.4, 1.0, 2.2, 2.3))

    assert kept_two == ["Does she know?", "The writing is slow."]


@pytest.mark.parametrize(
    "rated",
    [
        httpx2.Response(500, json={"error": {"code": "internal_server_error"}}),
        httpx2.ConnectError("down"),
        httpx2.Response(200, json={"answers": {}, "usage": {"input_tokens": 1}}),
        httpx2.Response(200, text="not json"),
    ],
)
def test_without_a_rating_their_own_thoughts_win(rated: Answer) -> None:
    kept_two = kept(LOVED, WHY, SOLD, words="short", rated=rated)

    assert kept_two == ["I loved his daughter.", "Does she know?"]


def test_nobody_waits_long_for_a_rating(monkeypatch: pytest.MonkeyPatch) -> None:
    async def slowly(*_: object, **__: object) -> list[float]:
        await asyncio.sleep(60)
        raise AssertionError("Nobody waits for this")

    monkeypatch.setattr(takeaways, "WAIT_FOR_RATING", 0.01)
    monkeypatch.setattr(Sarvam, "rate", slowly)

    kept_two = kept(LOVED, WHY, SOLD, words="short")

    assert kept_two == ["I loved his daughter.", "Does she know?"]


def test_nothing_is_rated_if_there_is_room_for_all() -> None:
    # A rating would fail
    assert kept(SOLD, LOVED, words="short", rated=ratings()) == [
        "He sold the shop in secret.",
        "I loved his daughter.",
    ]


def test_their_own_thoughts_come_first_in_the_order_they_said_them() -> None:
    assert kept(
        note("The end made me cry.", kind="feeling"),
        note("She took a train.", kind="event"),
        note("I think he lied.", kind="guess"),
        note("It rained.", kind="event"),
        words="short",
    ) == ["The end made me cry.", "I think he lied."]


def test_where_they_are_in_the_book_is_left_out() -> None:
    assert kept(
        note("I read page 1.", "how_far_they_read"),
        note("The chapter is called The Storm.", "name_of_the_chapter"),
        note("Four towns got rich from salt."),
        note("I skipped a few lines.", "how_far_they_read"),
        note("Why did they happen?"),
    ) == ["Four towns got rich from salt.", "Why did they happen?"]


def test_a_doubt_about_what_they_read_is_left_out() -> None:
    assert kept(
        note("I think I skipped some lines.", "how_far_they_read", kind="guess"),
        note("Four towns got rich from salt.", kind="idea"),
    ) == ["Four towns got rich from salt."]


def test_what_they_felt_about_a_chapter_is_kept() -> None:
    """Sarvam once said that this was only about where they are, and it was lost."""
    assert kept(
        note("I loved this chapter.", "how_far_they_read", kind="feeling"),
        note("Why did he lie?", kind="question"),
    ) == ["I loved this chapter.", "Why did he lie?"]


def test_where_they_are_is_kept_if_they_said_nothing_else() -> None:
    assert kept(
        note("I read page 1.", "how_far_they_read"),
        note("Traffic was bad.", "unrelated"),
    ) == ["I read page 1."]


def test_only_unrelated_talk_gives_no_takeaways() -> None:
    written, _ = write(notes("Traffic was bad", mood="calm", about="unrelated"))

    assert written == Notes(takeaways=[], mood="calm")


@pytest.mark.parametrize("language", [None, "ur-IN"])
def test_other_languages_are_left_to_sarvam(language: str | None) -> None:
    _, [asked] = write(notes(), language=language)

    assert "in the language they spoke." in asked["messages"][1]["content"]


def test_takeaways_are_tidied() -> None:
    written, _ = write(notes(" one\n thought ", "", "  ", "one thought", "another"))

    assert written.takeaways == ["one thought", "another"]


@pytest.mark.parametrize(
    "answer",
    [
        httpx2.Response(400, json={"error": {"code": "invalid_request_error"}}),
        httpx2.Response(402),
        httpx2.Response(500),
        httpx2.Response(502, text="<html>"),
        httpx2.ReadTimeout("slow"),
        httpx2.Response(200, text="not JSON"),
        httpx2.Response(200, json={"choices": []}),
        httpx2.Response(200, json=["odd"]),
        chat(None),
        chat("not JSON"),
        chat('{"notes": [{"note": "cut o', finish_reason="length"),
        chat('{"notes": [], "mood": "angry"}'),
        chat('{"notes": "one", "mood": "sad"}'),
        chat('{"notes": ["one"], "mood": "sad"}'),
        notes("one", about="something else"),
        chat('{"mood": "sad"}'),
    ],
)
def test_a_problem_gives_no_takeaways_and_is_not_paid_for_twice(answer: Answer) -> None:
    written, sent = write(answer)

    assert written == NOTHING
    assert len(sent) == 1


def test_an_answer_that_stops_early_keeps_its_notes() -> None:
    whole = json.dumps({"mood": "sad", "notes": [note("one"), note("two")]})

    # Sarvam was adding blank lines after the last note
    written, [asked] = write(chat(whole.removesuffix("]}") + "\n"))

    assert written == Notes(takeaways=["one", "two"], mood="sad")
    assert "\n\n" in asked["stop"]
    assert len(asked["stop"]) <= 4


@pytest.mark.parametrize(
    "last", ['{"note": "two", "about": "book", "kind":\n    ', '{"note": "tw', "{"]
)
def test_a_note_that_stops_halfway_does_not_lose_the_others(last: str) -> None:
    """Sarvam really stopped like this, and the whole recording had no takeaways."""
    start = json.dumps({"mood": "sad", "notes": [note("one")]}).removesuffix("]}")

    written, _ = write(chat(f"{start}, {last}"))

    kept = ["one", "two"] if "about" in last else ["one"]
    assert written == Notes(takeaways=kept, mood="sad")


def test_an_answer_that_ran_out_of_room_keeps_its_notes() -> None:
    whole = json.dumps({"mood": "sad", "notes": [note("one"), note("two")]})

    written, _ = write(chat(whole.removesuffix("]}") + "," + " " * 50, finish_reason="length"))

    assert written == Notes(takeaways=["one", "two"], mood="sad")


def test_it_tries_once_more_if_sarvam_was_busy() -> None:
    written, sent = write(httpx2.Response(503), notes("one"))

    assert written.takeaways == ["one"]
    assert len(sent) == 2


def test_the_tokens_are_counted() -> None:
    used = usage.start()

    async def ask() -> None:
        client = Sarvam("key", transport=httpx2.MockTransport(lambda _: notes("one")))
        await takeaways.write(client, WORDS, "hi-IN")
        await client.close()

    asyncio.run(ask())

    [call] = used.calls
    assert (call.job, call.model, call.unit) == ("takeaways", "sarvam-105b", "tokens")
    assert (call.amount_in, call.amount_out) == (420, 60)
    assert call.result == "ok"
    # Only speech counts toward the daily minutes
    assert used.speech_seconds_charged() == 0


def test_logs_say_nothing_about_what_was_said(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)

    write(notes("भरोसा", mood="angry"))

    assert "no takeaways" in caplog.text
    assert "भरोसा" not in caplog.text


def ask_the_fake(answer: FakeAnswer, words: str = WORDS) -> Notes:
    async def ask() -> Notes:
        fake = create_fake_sarvam(answer)
        try:
            return await takeaways.write(fake, words, "hi-IN")
        finally:
            await fake.close()

    return asyncio.run(ask())


def test_the_fake_repeats_the_readers_own_sentences() -> None:
    written = ask_the_fake("speech")

    assert written.takeaways == ["मुझे उसके भाई पे भरोसा नहीं है।", "ending ने shock कर दिया।"]
    assert written == ask_the_fake("speech")


@pytest.mark.parametrize("answer", ["no_takeaways", "busy", "no_credits", "unreachable"])
def test_the_fake_can_fail_to_write_them(answer: FakeAnswer) -> None:
    assert ask_the_fake(answer) == NOTHING


def test_the_samples_run(capsys: pytest.CaptureFixture[str]) -> None:
    """With the fake, so this says nothing about how good the prompt is."""
    asyncio.run(samples.main())

    printed = capsys.readouterr().out
    assert len(samples.SAMPLES) >= 10
    for sample in samples.SAMPLES:
        assert sample.words in printed
        assert sample.language in takeaways.LANGUAGES
    assert "fake Sarvam" in printed
