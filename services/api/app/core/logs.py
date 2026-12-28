"""Logs that never repeat what a reader said or sent."""

import logging
import traceback
from types import TracebackType

type ExcInfo = (
    tuple[type[BaseException], BaseException, TracebackType | None] | tuple[None, None, None]
)


class SafeFormatter(logging.Formatter):
    """Say which error it was and where, but not its message.

    Messages from the database and from input checks can hold a transcript or a token.
    """

    def formatException(self, ei: ExcInfo) -> str:
        parts: list[str] = []
        error = ei[1]
        while error is not None:
            name = f"{type(error).__module__}.{type(error).__qualname__}"
            parts.append("".join(traceback.format_tb(error.__traceback__)) + name)
            error = error.__cause__ or (None if error.__suppress_context__ else error.__context__)
        return "\nCaused by:\n".join(parts)


def without_search(record: logging.LogRecord) -> bool:
    """Shorten uvicorn's line for each request. What follows the "?" can be private.

    Covers get no line. They would show which books someone looked at.
    """
    if isinstance(record.args, tuple) and len(record.args) == 5:
        _, method, path, _, status = record.args
        if str(path).startswith("/v1/covers/"):
            return False
        record.msg, record.args = "%s %s %s", (method, str(path).partition("?")[0], status)
    return True


def set_up_logs() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(SafeFormatter("%(asctime)s %(levelname)s %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)

    # uvicorn brings its own log setup. Send its lines through ours instead
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logger = logging.getLogger(name)
        logger.handlers.clear()
        logger.propagate = True
    logging.getLogger("uvicorn.access").addFilter(without_search)

    # These write down every address we call, with what we searched for
    for name in ("httpx2", "httpcore2"):
        logging.getLogger(name).setLevel(logging.WARNING)
