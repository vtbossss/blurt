"""Every call to Sarvam AI. Nothing else in the app talks to it."""

import asyncio
import logging
from dataclasses import dataclass

import httpx2

from app.core.errors import ApiError

BASE_URL = "https://api.sarvam.ai"
SPEECH_TO_TEXT_MODEL = "saaras:v4"
TIMEOUT = httpx2.Timeout(20, connect=5)
RETRY_AFTER_SECONDS = 1.0

# Sending a recording again can cost credits twice. So we only do it when Sarvam never got
# the recording, or said it was too busy to start.
NEVER_ARRIVED = (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout)
BUSY = {429, 503}

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str | None


class Sarvam:
    def __init__(self, key: str, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self._has_key = bool(key)
        self._http = httpx2.AsyncClient(
            base_url=BASE_URL,
            headers={"api-subscription-key": key},
            timeout=TIMEOUT,
            transport=transport,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def transcribe(self, audio: bytes, content_type: str) -> Transcript:
        """Turn up to 30 seconds of speech into text, and find its language."""
        response = await self._post(
            "/speech-to-text",
            # The real file name can be personal, so it stays here
            files={"file": ("recording", audio, content_type)},
            # codemix keeps English words in English, and the rest in native script
            data={
                "model": SPEECH_TO_TEXT_MODEL,
                "mode": "codemix",
                "language_code": "unknown",
            },
        )
        if response.status_code in {400, 413, 422}:
            raise _refused_recording(response)
        if response.status_code != 200:
            raise _unavailable()
        body = response.json()
        return Transcript(text=body["transcript"].strip(), language=body["language_code"])

    async def _post(
        self, path: str, *, files: dict[str, tuple[str, bytes, str]], data: dict[str, str]
    ) -> httpx2.Response:
        """Send a request. Try once more only if Sarvam cannot have done the work."""
        if not self._has_key:
            logger.warning("There is no Sarvam key. Run: make config")
            raise _unavailable(retry=False)
        for last_try in (False, True):
            try:
                response = await self._http.post(path, files=files, data=data)
            except httpx2.TransportError as error:
                logger.warning("No answer from Sarvam: %s", type(error).__name__)
                if last_try or not isinstance(error, NEVER_ARRIVED):
                    raise _unavailable() from None
            else:
                if response.status_code != 200:
                    logger.warning(
                        "Sarvam answered %s: %s", response.status_code, _error(response, "code")
                    )
                if last_try or response.status_code not in BUSY:
                    return response
            await asyncio.sleep(RETRY_AFTER_SECONDS)
        raise AssertionError("The last try always returns or raises")


def _error(response: httpx2.Response, field: str) -> str:
    """One field of Sarvam's error, or nothing if the answer has another shape."""
    try:
        return str(response.json()["error"][field])
    except (ValueError, KeyError, TypeError):
        return ""


def _refused_recording(response: httpx2.Response) -> ApiError:
    if "duration exceeds" in _error(response, "message").lower():
        return ApiError(413, "audio_too_long", "Keep recordings under 30 seconds for now.")
    return ApiError(422, "audio_unreadable", "We couldn't open that recording.")


def _unavailable(*, retry: bool = True) -> ApiError:
    message = "We can't turn speech into text right now."
    return ApiError(503, "sarvam_unavailable", message, retry=retry)
