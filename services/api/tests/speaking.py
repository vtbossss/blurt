"""Speaking about a book, for tests that only care about the speech."""

from collections.abc import Awaitable, Callable
from uuid import uuid4

import httpx2
from fastapi.testclient import TestClient

from app.clients.sarvam import Sarvam

type Handler = Callable[[httpx2.Request], httpx2.Response | Awaitable[httpx2.Response]]


def create_sarvam(handler: Handler, key: str = "key") -> Sarvam:
    """A Sarvam whose speech answers come from `handler`. It never finds any takeaways."""

    async def answer(request: httpx2.Request) -> httpx2.Response:
        if request.url.path != "/speech-to-text":
            return _no_takeaways()
        answered = handler(request)
        return answered if isinstance(answered, httpx2.Response) else await answered

    return Sarvam(key, transport=httpx2.MockTransport(answer))


def speak(
    client: TestClient, audio: bytes, headers: dict[str, str] | None = None
) -> httpx2.Response:
    """Send a recording. It is always about the same book, but never the same recording."""
    book = client.post("/v1/books", headers=headers, json={"title": "A book", "author": "Someone"})
    # Without a good token there is no book
    book_id = book.json().get("id", uuid4())
    return client.post(
        f"/v1/books/{book_id}/entries",
        headers=headers,
        files={"audio": ("My diary.m4a", audio, "audio/x-m4a")},
        data={"client_id": str(uuid4())},
    )


def _no_takeaways() -> httpx2.Response:
    message = {"content": '{"takeaways": [], "mood": "neutral"}'}
    return httpx2.Response(
        200,
        json={
            "choices": [{"finish_reason": "stop", "message": message}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        },
    )
