"""Who is asking. Every /v1 endpoint needs this, except the one that creates a reader."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.repositories.tables import Reader
from app.services import readers

# Answers 401 by itself if the token is missing
_token = HTTPBearer(scheme_name="Reader token", description="From POST /v1/readers")


async def _current_reader(
    request: Request, credentials: Annotated[HTTPAuthorizationCredentials, Depends(_token)]
) -> Reader:
    reader = await readers.find(request.app.state.sessions, credentials.credentials)
    if reader is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, headers={"WWW-Authenticate": "Bearer"})
    return reader


CurrentReader = Annotated[Reader, Depends(_current_reader)]
