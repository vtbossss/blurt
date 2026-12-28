import asyncio
import importlib
import logging
from io import StringIO

import httpx2
import pytest
from pydantic import BaseModel, ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.logs import SafeFormatter, without_search
from app.core.settings import load_settings
from app.repositories import readers
from app.repositories.database import create_engine, create_sessions

SECRET = "वकील झूठा है"


class Note(BaseModel):
    pages: int


def written(error: BaseException) -> str:
    """What our logs say about an error."""
    output = StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(SafeFormatter("%(message)s"))
    trace = (type(error), error, error.__traceback__)
    handler.emit(logging.LogRecord("test", logging.ERROR, __file__, 1, "It broke", None, trace))
    return output.getvalue()


def test_a_crash_says_what_and_where_but_not_the_message() -> None:
    try:
        raise ValueError(SECRET)
    except ValueError as error:
        log = written(error)

    assert SECRET not in log
    assert "builtins.ValueError" in log
    assert "test_logs.py" in log


def test_the_first_cause_is_shown_without_its_message() -> None:
    try:
        try:
            Note.model_validate({"pages": SECRET})
        except ValidationError as first:
            assert SECRET in str(first)
            raise RuntimeError(SECRET) from first
    except RuntimeError as error:
        log = written(error)

    assert SECRET not in log
    assert "ValidationError" in log
    assert "RuntimeError" in log


@pytest.mark.usefixtures("tables")
def test_a_database_error_does_not_show_what_we_saved() -> None:
    token_hash = "f" * 64

    async def save_twice() -> None:
        engine = create_engine(load_settings().sqlalchemy_url)
        try:
            for _ in range(2):
                await readers.add(create_sessions(engine), token_hash)
        finally:
            await engine.dispose()

    with pytest.raises(IntegrityError) as caught:
        asyncio.run(save_twice())

    # Postgres repeats the value in its own message, so hiding ours is not enough
    assert token_hash in str(caught.value)
    log = written(caught.value)
    assert token_hash not in log
    assert "IntegrityError" in log


def test_request_lines_leave_out_the_search_and_the_address() -> None:
    record = logging.LogRecord(
        "uvicorn.access",
        logging.INFO,
        __file__,
        1,
        '%s - "%s %s HTTP/%s" %d',
        ("10.0.0.7:5000", "GET", "/v1/books/search?q=Godan", "1.1", 200),
        None,
    )

    assert without_search(record)
    assert record.getMessage() == "GET /v1/books/search 200"


def test_covers_get_no_line_because_they_show_which_books_someone_saw() -> None:
    args = ("1.2.3.4:5", "GET", "/v1/covers/7.jpg", "1.1", 200)
    record = logging.LogRecord(
        "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d', args, None
    )

    assert not without_search(record)


def test_addresses_we_call_are_not_logged(caplog: pytest.LogCaptureFixture) -> None:
    importlib.import_module("app.main")

    def answer(_: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200)

    with httpx2.Client(transport=httpx2.MockTransport(answer)) as client:
        client.get("https://books.example/search?q=Godan")

    assert "Godan" not in caplog.text
