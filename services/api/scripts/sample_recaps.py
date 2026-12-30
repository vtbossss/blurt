"""Makes the recaps of the sample book, which the app plays to people who are new.

First the words, then the sound: `make api-sample-words`, read them, `make api-sample-sound`.
Both use credits. Without a language they only make what is missing, so nothing is paid for twice.
"""

import argparse
import asyncio
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.clients.sarvam import Sarvam
from app.core import usage
from app.core.errors import ApiError
from app.repositories.tables import Entry
from app.services import audio, recaps, speaking
from app.services.takeaways import LANGUAGES
from scripts.samples import RUPEES_IN, RUPEES_OUT, create_sarvam

# What the reader said about the sample book, oldest first. These are the app's own words, `sample`
# in `apps/client/src/locales`. If they change there, change them here too
SAID: dict[str, list[str]] = json.loads(
    (Path(__file__).parent / "sample_book.json").read_text(encoding="utf-8")
)
RUPEES_PER_LETTER = 2 / 1000
# Far longer than any recap
LONGEST_SECONDS = 120
NOW = datetime(2026, 12, 27, 20, tzinfo=UTC)


@dataclass(frozen=True)
class SampleRecap:
    text: str
    # Nothing until there is sound for these words
    seconds: float | None = None


class Folder:
    """The recaps as files: the words in one, and an MP3 for each language."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._words = path / "recaps.json"

    def read(self) -> dict[str, SampleRecap]:
        if not self._words.exists():
            return {}
        saved = json.loads(self._words.read_text(encoding="utf-8"))
        return {language: SampleRecap(**recap) for language, recap in saved.items()}

    def save(self, language: str, recap: SampleRecap, sound: bytes | None = None) -> None:
        """After each language, so a problem with the next one loses nothing we paid for."""
        mp3 = self._path / f"{language}.mp3"
        if sound is None:
            # It would say the old words
            mp3.unlink(missing_ok=True)
        else:
            mp3.write_bytes(sound)
        saved = self.read() | {language: recap}
        in_order = {name: asdict(saved[name]) for name in LANGUAGES if name in saved}
        text = json.dumps(in_order, ensure_ascii=False, indent=2)
        self._words.write_text(f"{text}\n", encoding="utf-8")


async def write(sarvam: Sarvam, folder: Folder, only: str | None = None) -> list[str]:
    """The words, made the same way as a real recap. Gives back the languages that failed."""
    saved = folder.read()
    failed = []
    for language in [only] if only else [name for name in LANGUAGES if name not in saved]:
        entries = [
            # No chapter: the two are about different ones, and a recap names only the newest
            Entry(
                takeaways=[],
                mood="neutral",
                chapter="",
                transcript=said,
                language=language,
                created_at=NOW + timedelta(minutes=10 * number),
            )
            for number, said in enumerate(SAID[language])
        ]
        try:
            recap = await recaps.write(sarvam, entries[::-1], language, None, timedelta(hours=1))
        except ApiError:
            recap = None
        if recap is None:
            failed.append(language)
            continue
        folder.save(language, SampleRecap(recap.spoken))
        print(f"\n{language}, {len(recap.spoken)} letters\n{recap.spoken}")
    return failed


async def speak(sarvam: Sarvam, folder: Folder, only: str | None = None) -> list[str]:
    """The sound for the words we have. Gives back the languages that failed."""
    saved = folder.read()
    missing = [name for name, recap in saved.items() if recap.seconds is None]
    failed = []
    for language in [only] if only else missing:
        recap = saved.get(language)
        if recap is None:
            print(f"{language} has no words yet")
            failed.append(language)
            continue
        try:
            # Not the mood's slower voice. We compared both by ear, and this one is more natural
            sound = await speaking.speak(sarvam, recap.text, language, "neutral")
        except ApiError:
            failed.append(language)
            continue
        seconds = round(audio.length(sound, LONGEST_SECONDS), 1)
        folder.save(language, SampleRecap(recap.text, seconds), sound)
        print(f"{language}  {seconds} seconds, {len(sound) // 1000} KB")
    return failed


def rupees(calls: list[usage.SarvamCall]) -> float:
    total = 0.0
    for call in calls:
        if call.unit == "characters":
            total += call.amount_in * RUPEES_PER_LETTER
        elif call.unit == "tokens":
            wrote = call.amount_out or 0
            total += (call.amount_in * RUPEES_IN + wrote * RUPEES_OUT) / 1_000_000
    return total


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["words", "sound"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--language", choices=LANGUAGES, help="Make this one again")
    asked = parser.parse_args()

    used = usage.start()
    sarvam = create_sarvam()
    make = write if asked.step == "words" else speak
    failed = await make(sarvam, Folder(asked.folder), asked.language)
    await sarvam.close()
    print(f"\nAbout ₹{rupees(used.calls):.2f}")
    if sarvam.fake:
        print("These came from the fake Sarvam, so do not give them to the app.")
    if failed:
        raise SystemExit(f"Not made: {', '.join(failed)}. Run it again to try only those.")


if __name__ == "__main__":
    asyncio.run(main())
