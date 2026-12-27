"""The internet address a request came from, for the daily limits."""

from typing import Annotated

from fastapi import Depends, Request


def _address(request: Request) -> str:
    return request.client.host if request.client else ""


Address = Annotated[str, Depends(_address)]
