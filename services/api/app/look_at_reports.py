"""Shows the blurts that people reported, one by one, and asks what to do with each.

On a laptop: `make look-at-reports`. On the live server: `make server-reports`. It shows only what
was public already, never who wrote or reported it, and never a journal.
"""

import asyncio
from collections import Counter

from app.core.settings import load_settings
from app.repositories import blurts
from app.repositories.database import Sessions, create_engine, create_sessions

ASK = "  Type r to remove it for everyone, k to keep it, or press Enter to decide later: "


async def look(sessions: Sessions) -> None:
    reported = await blurts.find_reported(sessions)
    if not reported:
        print("No reports. All good.")
        return
    print(f"{len(reported)} to look at. The hidden ones come first.")
    for number, one in enumerate(reported, 1):
        reasons = ", ".join(f"{many} {reason}" for reason, many in Counter(one.reasons).items())
        by = f" by {one.author}" if one.author else ""
        print(f"\n{number}. {'HIDDEN' if one.hidden else 'Still shown'}. Reported as: {reasons}")
        print(f"  Book: {one.title}{by}")
        print(f"  {one.text}")
        try:
            answer = (await asyncio.to_thread(input, ASK)).strip().lower()
        except EOFError:
            # Nobody is at the keyboard
            print("\nNothing more was changed.")
            return
        if answer == "r":
            await blurts.take_down(sessions, one.id)
            print("  Removed.")
        elif answer == "k":
            await blurts.keep(sessions, one.id)
            print("  Everyone can see it, and reports do not hide it again.")
        else:
            print("  Left as it is.")
    print("\nDone. Open apps see the changes within about 15 seconds.")


async def main() -> None:
    engine = create_engine(load_settings().sqlalchemy_url)
    try:
        await look(create_sessions(engine))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
