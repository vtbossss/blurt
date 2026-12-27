import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path

import pytest

from app.clients import sarvam
from app.clients.fake_sarvam import create_fake_sarvam
from app.clients.sarvam import Sarvam
from app.core.settings import FakeAnswer
from app.services.takeaways import LANGUAGES
from app.services.voices import VOICES
from scripts.sample_recaps import SAID, Folder, SampleRecap, speak, write

type Step = Callable[[Sarvam, Folder, str | None], Awaitable[list[str]]]


def run(step: Step, folder: Folder, only: str | None = None, answer: FakeAnswer = "speech") -> int:
    """How many languages failed."""

    async def ask() -> list[str]:
        client = create_fake_sarvam(answer)
        try:
            return await step(client, folder, only)
        finally:
            await client.close()

    return len(asyncio.run(ask()))


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sarvam, "RETRY_AFTER_SECONDS", 0)


def test_the_sample_book_is_in_every_language() -> None:
    assert SAID.keys() == LANGUAGES.keys() == VOICES.keys()
    assert all(len(said) == 2 for said in SAID.values())


def test_words_come_first_and_then_the_sound(tmp_path: Path) -> None:
    folder = Folder(tmp_path)

    assert run(write, folder) == 0

    written = folder.read()
    assert list(written) == list(LANGUAGES)
    assert all(recap.text and recap.seconds is None for recap in written.values())
    assert not list(tmp_path.glob("*.mp3"))

    assert run(speak, folder) == 0

    spoken = folder.read()
    assert all(recap.seconds for recap in spoken.values())
    assert {mp3.stem for mp3 in tmp_path.glob("*.mp3")} == set(LANGUAGES)
    assert [recap.text for recap in spoken.values()] == [recap.text for recap in written.values()]


def test_only_what_is_missing_is_made(tmp_path: Path) -> None:
    folder = Folder(tmp_path)
    ours = SampleRecap("Last time, he told his father.", 9)
    folder.save("en-IN", ours, b"our sound")

    run(write, folder)
    run(speak, folder)

    assert folder.read()["en-IN"] == ours
    assert (tmp_path / "en-IN.mp3").read_bytes() == b"our sound"


def test_one_language_can_be_made_again(tmp_path: Path) -> None:
    folder = Folder(tmp_path)
    folder.save("en-IN", SampleRecap("Wrong.", 9), b"wrong")
    folder.save("hi-IN", SampleRecap("सही।", 9), b"right")

    run(write, folder, "en-IN")

    # The old sound says the old words
    assert folder.read()["en-IN"].seconds is None
    assert not (tmp_path / "en-IN.mp3").exists()

    run(speak, folder, "en-IN")

    assert folder.read()["en-IN"].seconds
    assert (tmp_path / "hi-IN.mp3").read_bytes() == b"right"


def test_a_problem_keeps_what_we_have(tmp_path: Path) -> None:
    folder = Folder(tmp_path)
    ours = SampleRecap("Last time, he told his father.", 9)
    folder.save("en-IN", ours, b"our sound")

    assert run(write, folder, "en-IN", answer="busy") == 1
    assert run(speak, folder, "en-IN", answer="busy") == 1
    # There are no words to speak
    assert run(speak, folder, "hi-IN") == 1

    assert folder.read() == {"en-IN": ours}
    assert (tmp_path / "en-IN.mp3").read_bytes() == b"our sound"
