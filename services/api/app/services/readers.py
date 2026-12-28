"""Guests: a new reader gets a private token, and the token finds them again. They can also
change their settings, and delete everything."""

import hashlib
import secrets
from dataclasses import dataclass, field
from uuid import UUID

from app.core import usage
from app.repositories import readers
from app.repositories.database import Sessions
from app.repositories.tables import Reader
from app.services.blurts import Window
from app.services.limits import NewGuests
from app.services.recordings import Recordings

TOKEN_BYTES = 32


@dataclass(frozen=True)
class NewReader:
    reader_id: UUID
    # Hidden if it is ever printed
    token: str = field(repr=False)


async def create(sessions: Sessions, new_guests: NewGuests, address: str) -> NewReader:
    new_guests.add(address)
    token = secrets.token_urlsafe(TOKEN_BYTES)
    reader = await readers.add(sessions, hash_secret(token))
    usage.current().reader_id = reader.id
    return NewReader(reader_id=reader.id, token=token)


async def find(sessions: Sessions, token: str) -> Reader | None:
    reader = await readers.find_by_token_hash(sessions, hash_secret(token))
    if reader:
        usage.current().reader_id = reader.id
    return reader


async def change_settings(
    sessions: Sessions, reader: Reader, changes: dict[str, str | None]
) -> Reader:
    """Save only the settings in `changes`, and keep the others."""
    if not changes:
        return reader
    return await readers.update(sessions, reader.id, changes)


async def remove(
    sessions: Sessions, recordings: Recordings, window: Window, reader_id: UUID
) -> None:
    """Delete a reader and everything of theirs, for good."""
    await readers.remove(sessions, reader_id)
    recordings.forget_reader(reader_id)
    await window.forget_reader(reader_id)
    # So this request's own row does not name them again
    usage.current().reader_id = None


def hash_secret(secret: str) -> str:
    # A fast hash is enough: ours are long and random, so nobody can guess them
    return hashlib.sha256(secret.encode()).hexdigest()
