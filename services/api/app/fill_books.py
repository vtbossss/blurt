"""Fills our own list of books now, on a laptop. The live backend does it by itself.

`make db-fill-books`. It asks only Open Library, which is free, and is safe to run again.
"""

import asyncio

from app.clients.open_library import OpenLibrary
from app.core.logs import set_up_logs
from app.core.settings import load_settings
from app.repositories.database import create_engine, create_sessions
from app.services import book_list, popular_books


async def main() -> None:
    set_up_logs()
    settings = load_settings()
    engine = create_engine(settings.sqlalchemy_url)
    open_library = OpenLibrary(email=settings.open_library_email)
    print("Getting about 85,000 books from Open Library. This takes about 30 minutes.")
    try:
        done = await book_list.refresh(
            open_library, create_sessions(engine), popular_books.PICKED_IDS
        )
    finally:
        await open_library.close()
        await engine.dispose()
    if not done:
        raise SystemExit("Open Library did not give all of them. Run it again in a while.")
    print("Done. The search looks here first now.")


if __name__ == "__main__":
    asyncio.run(main())
