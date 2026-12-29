"""Tries if we find how far someone must be from the story, on made-up entries.

`make api-story-samples`. It uses credits, so it asks first. Run it after a change to a map.
"""

import asyncio
import json
import sys
from pathlib import Path
from time import monotonic

from app.core import usage
from app.services import story
from scripts.samples import create_sarvam

# The live app uses the same account, so stay slow
SECONDS_BETWEEN = 2.4
# The book, what they said, and the percent of the event. Nothing if they tell none
SAID: list[tuple[str, str, int | None]] = [
    (title, words, right)
    for title, words, right in json.loads(
        (Path(__file__).parent / "story_samples.json").read_text("utf-8")
    )
]


async def main(first: int = 0, step: int = 1) -> None:
    used = usage.start()
    sarvam = create_sarvam()
    found_right = missed = wrong = silent = loud = 0
    for title, words, right in SAID[first::step]:
        began, before = monotonic(), len(used.calls)
        event = await story.find(sarvam, title, "", words)
        found = event.percent if event else None
        if found == right:
            found_right += right is not None
            silent += right is None
        else:
            missed += found is None
            loud += right is None
            wrong += found is not None and right is not None
            print(f"\n{title}: {words}\n   wanted {right}, got {found}")
        asked = len(used.calls) - before
        if not sarvam.fake:
            await asyncio.sleep(max(0, asked * step * SECONDS_BETWEEN - (monotonic() - began)))
    await sarvam.close()
    print(f"\n{found_right} events right, {missed} not noticed, {wrong} wrong")
    print(f"{silent} times rightly silent, {loud} times not")


if __name__ == "__main__":
    asyncio.run(main(*map(int, sys.argv[1:])))
