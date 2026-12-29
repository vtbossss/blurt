"""Shows the lists of ideas that wrote themselves, the newest first, and removes wrong ones.

On a laptop: `make look-at-ideas`. On the live server: `make server-ideas`. They are live already,
so this is only to look. It shows books and never who asked about them.
"""

import asyncio

from app.core.settings import load_settings
from app.repositories import book_ideas, catalogue
from app.repositories.database import Sessions, create_engine, create_sessions

HOW_MANY = 50
ASK = "  Press Enter for the next, r to remove this list for everyone, or q to stop: "


async def look(sessions: Sessions) -> None:
    lists = await book_ideas.newest(sessions, at_most=HOW_MANY)
    if not lists:
        print("No list has written itself yet.")
        return
    books = await catalogue.find_by_ids(sessions, [one.catalogue_id for one in lists])
    print(f"The newest {len(lists)}.")
    for number, one in enumerate(lists, 1):
        book = books.get(one.catalogue_id)
        print(f"\n{number}. {book.title if book else one.catalogue_id}")
        print(f'  From the Wikipedia page "{one.page}"')
        for idea in one.ideas:
            print(f"  - {idea}")
        try:
            answer = (await asyncio.to_thread(input, ASK)).strip().lower()
        except EOFError:
            # Nobody is at the keyboard
            print("\nNothing more was changed.")
            return
        if answer == "q":
            break
        if answer == "r":
            await book_ideas.empty(sessions, one.catalogue_id)
            print("  Removed. That book gets questions again.")
    print("\nDone.")


async def main() -> None:
    engine = create_engine(load_settings().sqlalchemy_url)
    try:
        await look(create_sessions(engine))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
