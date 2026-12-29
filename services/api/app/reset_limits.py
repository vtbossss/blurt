"""Starts today's counts again, for one reader or for everyone. Asks a person first.

On a laptop: `make reset-limits`. On the live server: `make server-reset-limits`.
"""

import argparse
import asyncio
from uuid import UUID

from app.core.settings import Settings, load_settings
from app.repositories import daily_use
from app.repositories.database import Sessions, create_engine, create_sessions
from app.repositories.tables import PhotoUse, RecapUse, SpeechUse
from app.services.limits import EVERYONE, today

# The longest recap, of a whole book, and a minute of speech, with Sarvam's prices of Dec 27, 2026
RUPEES_FOR_A_RECAP = 1.5
RUPEES_FOR_A_MINUTE = 0.49
# A photo of a page, and the check of it. From Dec 29, 2026
RUPEES_FOR_A_PHOTO = 0.55


async def reset(sessions: Sessions, settings: Settings, reader: UUID | None) -> None:
    who = str(reader) if reader else EVERYONE
    recaps = settings.daily_recaps_per_reader if reader else settings.daily_recaps
    seconds = settings.daily_speech_seconds_per_reader if reader else settings.daily_speech_seconds
    used = await daily_use.find(sessions, RecapUse, today(), who)
    spoken = await daily_use.find(sessions, SpeechUse, today(), who)
    photos = settings.daily_photos_per_reader if reader else settings.daily_photos
    read = await daily_use.find(sessions, PhotoUse, today(), who)
    rupees = used * RUPEES_FOR_A_RECAP + spoken / 60 * RUPEES_FOR_A_MINUTE
    rupees += read * RUPEES_FOR_A_PHOTO
    print(f"Used today by {'this reader' if reader else 'everyone together'}:")
    print(f"  New recaps: {used:.0f} of {recaps}")
    print(f"  Speech:     {spoken / 60:.1f} of {seconds / 60:.0f} minutes")
    print(f"  Photos:     {read:.0f} of {photos}")
    if reader:
        print(
            "They can use it all again. What they used still counts for their"
            " internet address, and for everyone together."
        )
    else:
        print("Every reader can use it all again.")
    print(f"That can cost up to about ₹{rupees:.0f} more today.")
    try:
        answer = await asyncio.to_thread(input, "Type yes to start today's counts again: ")
    except EOFError:
        # Nobody is at the keyboard
        answer = ""
    if answer != "yes":
        print("Nothing was changed.")
        return
    await daily_use.reset(sessions, today(), [who] if reader else None)
    print("Today's counts start again from zero.")


async def main(reader: UUID | None) -> None:
    settings = load_settings()
    engine = create_engine(settings.sqlalchemy_url)
    try:
        await reset(create_sessions(engine), settings, reader)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reader", type=UUID)
    asyncio.run(main(parser.parse_args().reader))
