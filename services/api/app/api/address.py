"""The internet address a request came from, for our limits."""

from typing import Annotated

from fastapi import Depends, Request


def address_of(request: Request) -> str:
    return request.client.host if request.client else ""


Address = Annotated[str, Depends(address_of)]
