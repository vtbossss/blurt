"""Records every /v1 request: which endpoint, how it went and how long it took."""

from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.usage import start
from app.services import usage

# Dozens on one page. They would hide what people really do
PICTURES = "/v1/covers/"
# What our own tests call themselves, such as `make api-try on=live`. They are not people, so they
# leave no row, unless our side breaks. The limits still count them, so this name helps nobody
TESTS = b"blurt-test"


class RecordUsage:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        used = start()
        status = 500
        began = perf_counter()

        async def watch(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self._app(scope, receive, watch)
        finally:
            milliseconds = round((perf_counter() - began) * 1000)
            # The pattern, such as /v1/books/{id}. The real address can be private. There is
            # none if the address does not exist, so strangers guessing add no rows.
            pattern = getattr(scope.get("route"), "path", "")
            routine = pattern.startswith(PICTURES) or (used.routine and status < 400)
            sessions = scope["app"].state.sessions
            is_test = (b"user-agent", TESTS) in scope["headers"]
            if is_test:
                used.reader_id = None
            # The reader already has their answer, so none of this keeps them waiting
            if is_test and status < 500:
                # What Sarvam charged for a test is still our money
                if used.calls:
                    await usage.save_calls(sessions, used)
            elif pattern.startswith("/v1/") and not routine:
                await usage.save(
                    sessions,
                    used,
                    endpoint=f"{scope['method']} {pattern}",
                    status=status,
                    milliseconds=milliseconds,
                )
