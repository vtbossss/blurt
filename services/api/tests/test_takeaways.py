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


def note(line: str, about: str = "book", *, goes_on: bool = False) -> dict[str, object]:
    return {"note": line, "about": about, "goes_on": goes_on}


def joined(*lines: dict[str, object]) -> list[str]:
    written, _ = write(chat(json.dumps({"notes": lines, "mood": "tense"})))
    return written.takeaways


def write(*answers: Answer, language: str | None = "hi-IN") -> tuple[Notes, list[dict[str, Any]]]:
    """Ask a Sarvam that gives these answers in order. Also returns what it was sent."""
    sent: list[dict[str, Any]] = []
    left = iter(answers)

    def handler(request: httpx2.Request) -> httpx2.Response:
        assert request.url == "https://api.sarvam.ai/v2/chat/completions"
        sent.append(json.loads(request.content))
        answer = next(left)
        if isinstance(answer, Exception):
            raise answer
        return answer

    async def ask() -> Notes:
        client = Sarvam("key", transport=httpx2.MockTransport(handler))
        try:
            return await takeaways.write(client, WORDS, language)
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
    assert user["content"] == f"Write the notes in Hindi. The reader said:\n\n{WORDS}"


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
    assert "tense" in wanted["schema"]["properties"]["mood"]["enum"]


def test_unrelated_talk_is_left_out() -> None:
    lines = [
        note("The king scared me", "book"),
        note("I miss my grandfather", "reader"),
        note("Traffic was bad", "unrelated"),
    ]
    written, _ = write(chat(json.dumps({"notes": lines, "mood": "tense"})))

    assert written.takeaways == ["The king scared me", "I miss my grandfather"]


def test_notes_about_the_same_thought_become_one_takeaway() -> None:
    assert joined(
        note("I thought the king would shout."),
        note("He only smiled", goes_on=True),
        note("that scared me.", goes_on=True),
        note("My uncle smiled like that too.", "reader"),
    ) == [
        "I thought the king would shout. He only smiled, that scared me.",
        "My uncle smiled like that too.",
    ]


def test_joined_takeaways_stay_short_and_lose_nothing() -> None:
    lines = [letter * 100 + "." for letter in "abc"]

    first, *others = (note(line, goes_on=True) for line in lines)

    assert joined(first, *others) == [f"{lines[0]} {lines[1]}", lines[2]]


def test_nothing_is_joined_across_unrelated_talk() -> None:
    assert joined(
        note("Traffic was bad.", "unrelated"),
        note("The king scared me.", goes_on=True),
        note("My phone is dying.", "unrelated", goes_on=True),
        note("The queen left.", goes_on=True),
    ) == ["The king scared me.", "The queen left."]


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
    "last", ['{"note": "two", "about": "book", "goes_on":\n    ', '{"note": "tw', "{"]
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
