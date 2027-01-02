"""One error format for the whole API. The codes are in docs/api-contract.md."""

import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request, Response, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core import usage
from app.schemas.errors import ErrorCode, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


class ApiError(Exception):
    """Raise this when a request cannot be done. The app may show `message` to the reader."""

    def __init__(
        self,
        status_code: int,
        code: ErrorCode,
        message: str,
        *,
        retry: bool = False,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retry = retry
        self.headers = headers


def not_found() -> ApiError:
    """Also for something that exists but belongs to someone else, so nobody can tell."""
    return ApiError(404, "not_found", "We couldn't find that.")


def too_soon(seconds: int) -> ApiError:
    """The same answer as `too_fast`, for one thing that needs a short wait."""
    message = "Wait a moment, then try again."
    headers = {"Retry-After": str(seconds)}
    return ApiError(429, "server_error", message, retry=True, headers=headers)


def add_error_handlers(app: FastAPI) -> None:
    app.exception_handler(ApiError)(_on_api_error)
    app.exception_handler(HTTPException)(_on_http_error)
    app.exception_handler(RequestValidationError)(_on_invalid_input)
    app.add_middleware(_AnswerCrashes)


class _AnswerCrashes:
    """Answer in our format when our own code breaks.

    A handler for `Exception` would run outside the CORS check, so a browser could not read
    the answer. This runs inside it.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        started = False

        async def watch(message: Message) -> None:
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self._app(scope, receive, watch)
        except Exception:
            if started:
                # Half an answer is already sent, so we cannot send another
                raise
            logger.exception("The backend broke")
            await _server_error()(scope, receive, send)


async def _on_api_error(_: Request, error: ApiError) -> Response:
    return _answer(
        error.status_code, error.code, error.message, retry=error.retry, headers=error.headers
    )


async def _on_http_error(_: Request, error: HTTPException) -> Response:
    """Errors FastAPI raises itself, such as an address that does not exist."""
    match error.status_code:
        case status.HTTP_401_UNAUTHORIZED:
            code: ErrorCode = "unauthorized"
            message = "We don't know who is asking."
        case status.HTTP_404_NOT_FOUND:
            code, message = "not_found", "We couldn't find that."
        case client_error if client_error < 500:
            code, message = "invalid_input", "That request doesn't work here."
        case _:
            return _server_error(error.status_code)
    return _answer(error.status_code, code, message, headers=error.headers)


async def _on_invalid_input(_: Request, error: RequestValidationError) -> Response:
    # Name the fields only. Never repeat what was sent: it can be private.
    names = dict.fromkeys(
        str(item["loc"][1])
        for item in error.errors()
        if len(item["loc"]) > 1 and isinstance(item["loc"][1], str)
    )
    message = "Something is missing or wrong"
    if names:
        message += f": {', '.join(names)}"
    return _answer(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid_input", f"{message}.")


def too_fast(seconds: int) -> Response:
    """One internet address asks too often. The app offers to try again."""
    return _answer(
        status.HTTP_429_TOO_MANY_REQUESTS,
        "server_error",
        "That was a lot at once. Wait a minute, then try again.",
        retry=True,
        headers={"Retry-After": str(seconds)},
    )


def _server_error(status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR) -> Response:
    return _answer(status_code, "server_error", "Something went wrong. Try again.", retry=True)


def _answer(
    status_code: int,
    code: ErrorCode,
    message: str,
    *,
    retry: bool = False,
    headers: Mapping[str, str] | None = None,
) -> Response:
    usage.current().error_code = code
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, retry=retry))
    return JSONResponse(body.model_dump(), status_code=status_code, headers=headers)
