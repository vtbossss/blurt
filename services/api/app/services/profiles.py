"""What readers say about themselves. Everything is optional, and only they see it."""

from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError

from app.core.errors import not_found
from app.repositories import profiles
from app.repositories.database import Sessions
from app.repositories.tables import Profile


async def find(sessions: Sessions, reader_id: UUID) -> Profile:
    saved = await profiles.find(sessions, reader_id)
    return saved or Profile(name="", line="", card_colours=None, card_picture="books")


async def change(sessions: Sessions, reader_id: UUID, changes: dict[str, Any]) -> Profile:
    """Save only what is in `changes`, and keep the rest."""
    if not changes:
        return await find(sessions, reader_id)
    try:
        return await profiles.change(sessions, reader_id, changes)
    except IntegrityError:
        # The reader deleted everything at the same moment
        raise not_found() from None
