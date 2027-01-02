"""Who is asking. Every /v1 endpoint needs this, except the one that creates a reader."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.repositories.tables import Reader
from app.services import readers
from app.services.readers import KnownReaders

# Answers 401 by itself if the token is missing
_token = HTTPBearer(scheme_name="Reader token", description="From POST /v1/readers")


async def _current_reader(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials, Depends(_token)]
) -> Reader:
    reader = await readers.find(request.app.state.sessions, credentials.credentials)
    if reader is None:
        raise _unknown()
    return reader


async def _known_reader(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials, Depends(_token)]
) -> UUID:
    known: KnownReaders = request.app.state.known_readers
    reader_id = await known.find(request.app.state.sessions, credentials.credentials)
    if reader_id is None:
        raise _unknown()
    return reader_id


def _device(credentials: Annotated[HTTPAuthorizationCredentials, Depends(_token)]) -> str:
    return readers.hash_secret(credentials.credentials)


def _unknown() -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"})


CurrentReader = Annotated[Reader, Depends(_current_reader)]
# The hash of the token that asks. One reader can have several devices
Device = Annotated[str, Depends(_device)]
# Only their ID, and mostly from memory. For what open apps ask every few seconds
KnownReaderId = Annotated[UUID, Depends(_known_reader)]
