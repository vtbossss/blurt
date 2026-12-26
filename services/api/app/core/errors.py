"""One error format for the whole API. The codes are in docs/api-contract.md."""

from collections.abc import Mapping

from fastapi import FastAPI, Request, Response, status
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas.errors import ErrorCode, ErrorDetail, ErrorResponse


class ApiError(Exception):
    """Raise this when a request cannot be done. The app may show `message` to the reader."""

    def __init__(
        self, status_code: int, code: ErrorCode, message: str, *, retry: bool = False
    ) -> None:
        super().__init__(code)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.retry = retry


def add_error_handlers(app: FastAPI) -> None:
    app.exception_handler(ApiError)(_on_api_error)
    app.exception_handler(HTTPException)(_on_http_error)
    app.exception_handler(RequestValidationError)(_on_invalid_input)


async def _on_api_error(_: Request, error: ApiError) -> Response:
    return _answer(error.status_code, error.code, error.message, retry=error.retry)


async def _on_http_error(request: Request, error: HTTPException) -> Response:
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
            # The contract has no code for our own failures yet
            return await http_exception_handler(request, error)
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


def _answer(
    status_code: int,
    code: ErrorCode,
    message: str,
    *,
    retry: bool = False,
    headers: Mapping[str, str] | None = None,
) -> Response:
    body = ErrorResponse(error=ErrorDetail(code=code, message=message, retry=retry))
    return JSONResponse(body.model_dump(), status_code=status_code, headers=headers)
