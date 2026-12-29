"""Every call to Sarvam AI. Nothing else in the app talks to it."""

import asyncio
import binascii
import json
import logging
from base64 import b64decode
from collections.abc import Sequence
from dataclasses import dataclass, replace
from time import monotonic, perf_counter
from typing import Any, TypedDict, Unpack
from urllib.parse import quote

import httpx2

from app.core import usage
from app.core.errors import ApiError
from app.core.usage import Job, Result, SarvamCall, Unit

BASE_URL = "https://api.sarvam.ai"
SPEECH_TO_TEXT_MODEL = "saaras:v4"
LONGEST_HINT = 64
CHAT_MODEL = "sarvam-105b"
# Writes nothing. It gives a number for each answer to a question, for less than half the price
DECISION_MODEL = "sarvam-prism"
# Reads a photo of a page. It is slower than the others, so it works in the background there
PAGE_MODEL = "sarvam-vision-v1"
PAGE_WAIT_SECONDS = 50.0
PAGE_CHECK_SECONDS = 1.5
PAGE_READ = {"completed", "partially_completed"}
PAGE_FAILED = {"failed", "rejected"}
# Not what the page says. Sarvam also describes each picture, and that is not from the book
NOT_THE_TEXT = {"header", "footer", "page-number", "folio", "image", "photograph", "advertisement"}
# Low, so it stays close to what the reader said
TEMPERATURE = 0.2
# Sometimes it adds blank lines to its JSON until it runs out of room. Good JSON has none, so this
# stops it at the first one
BLANK_LINES = ["\n\n", "\n \n", "\n  \n"]
# Clear for a voice, and small enough for mobile data
VOICE_SAMPLE_RATE = 24000
TIMEOUT = httpx2.Timeout(20, connect=5)
RETRY_AFTER_SECONDS = 1.0

# Sending a recording again can cost credits twice. So we only do it when Sarvam never got
# the recording, or said it was too busy to start.
NEVER_ARRIVED = (httpx2.ConnectError, httpx2.ConnectTimeout, httpx2.PoolTimeout)
BUSY = {429, 503}
# No credits left, or a key that does not work. Sarvam did nothing then, so nothing is paid twice
CANNOT_PAY = {402, 403}
# Then we try the first key again, so that new credits are found without a restart
BACKUP_SECONDS = 60 * 60

RESULTS: dict[int, Result] = {
    200: "ok",
    201: "ok",
    400: "refused",
    402: "no_credits",
    403: "wrong_key",
    413: "refused",
    422: "refused",
    429: "busy",
    503: "busy",
}

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Transcript:
    text: str
    language: str | None


@dataclass(frozen=True)
class Question:
    """One that is answered with yes or no. `yes` and `no` say when."""

    ask: str
    yes: str
    no: str


class _Body(TypedDict, total=False):
    """What a request carries: a form with a file, or JSON."""

    files: dict[str, tuple[str, bytes, str]]
    data: dict[str, str]
    json: dict[str, Any]


class Sarvam:
    def __init__(
        self,
        key: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        *,
        backup_key: str = "",
        fake: bool = False,
    ) -> None:
        self._key = key
        # Another account's, only for when the first has no credits left or its key stops working.
        # Never to send more at once: Sarvam's limits are for each account
        self._backup_key = backup_key
        self._use_backup_until = 0.0
        self.fake = fake
        self._http = httpx2.AsyncClient(
            base_url=BASE_URL,
            timeout=TIMEOUT,
            transport=transport,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def transcribe(self, wav: bytes, seconds: float, hints: Sequence[str] = ()) -> Transcript:
        """Turn up to 30 seconds of speech into text, and find its language.

        Hints are names that may come up, so they are spelled right. At most 50, each up to
        `LONGEST_HINT` letters.
        """
        # codemix keeps English words in English, and the rest in native script
        data = {"model": SPEECH_TO_TEXT_MODEL, "mode": "codemix", "language_code": "unknown"}
        if hints:
            data["keyterms"] = json.dumps(list(hints), ensure_ascii=False)
        response, call = await self._post(
            "/speech-to-text",
            job="speech",
            model=SPEECH_TO_TEXT_MODEL,
            unit="seconds",
            amount=seconds,
            files={"file": ("recording.wav", wav, "audio/wav")},
            data=data,
        )
        if response.status_code in {400, 413, 422}:
            raise ApiError(422, "audio_unreadable", "We couldn't open that recording.")
        if response.status_code != 200:
            raise unavailable()
        body = response.json()
        # The docs say it is always there. But for a part without any speech, Sarvam leaves it out,
        # and then one quiet part lost the whole recording
        call.language = body.get("language_code")
        # The database cannot save this character
        text = body["transcript"].replace("\x00", "").strip()
        return Transcript(text=text, language=call.language)

    async def ask(
        self,
        job: Job,
        *,
        instructions: str,
        text: str,
        answer_shape: dict[str, Any],
        max_tokens: int,
    ) -> str:
        """Ask Sarvam 105B for JSON in the given shape.

        Check it before using it. The end is missing if we stopped it at a blank line, or if it
        ran out of room.
        """
        response, call = await self._post(
            "/v2/chat/completions",
            job=job,
            model=CHAT_MODEL,
            unit="tokens",
            # Sarvam counts them, and tells us in its answer
            amount=0,
            json={
                "model": CHAT_MODEL,
                "messages": [
                    {"role": "system", "content": instructions},
                    {"role": "user", "content": text},
                ],
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": job, "strict": True, "schema": answer_shape},
                },
                "max_tokens": max_tokens,
                "stop": BLANK_LINES,
                "temperature": TEMPERATURE,
                # Off. It is on if we leave this out, and is billed as output
                "reasoning_effort": None,
            },
        )
        if response.status_code != 200:
            raise unavailable()
        try:
            body = response.json()
            call.amount_in = body["usage"]["prompt_tokens"]
            call.amount_out = body["usage"]["completion_tokens"]
            choice = body["choices"][0]
            content = choice["message"]["content"]
        except (ValueError, LookupError, TypeError):
            logger.warning("Sarvam answered in another shape")
            raise unavailable() from None
        if choice.get("finish_reason") != "stop":
            logger.warning("Sarvam did not finish its answer")
        if not isinstance(content, str):
            raise unavailable()
        return content

    async def rate(
        self, job: Job, *, about: str, questions: Sequence[str], levels: Sequence[str]
    ) -> list[float]:
        """One number for each question about a text, from 0 for the first level to the last."""
        asked = [{"type": "score", "instructions": ask, "criteria": levels} for ask in questions]
        return await self._decide(job, about, asked, "score")

    async def judge(
        self, job: Job, *, about: str, questions: Sequence[str], yes: str, no: str
    ) -> list[float]:
        """For each question, how likely the answer is yes, from 0 to 1. `yes` and `no` say when."""
        return await self.judge_each(
            job, about=about, questions=[Question(ask, yes, no) for ask in questions]
        )

    async def judge_each(
        self, job: Job, *, about: str, questions: Sequence[Question]
    ) -> list[float]:
        """The same, for questions that each have their own yes and no."""
        asked = [
            {
                "type": "noul",
                "instructions": one.ask,
                "criteria": {"true": one.yes, "false": one.no},
            }
            for one in questions
        ]
        return await self._decide(job, about, asked, "noul")

    async def _decide(
        self, job: Job, about: str, questions: Sequence[dict[str, Any]], answer: str
    ) -> list[float]:
        asked = {str(number): question for number, question in enumerate(questions)}
        response, call = await self._post(
            "/v2/systemone",
            job=job,
            model=DECISION_MODEL,
            unit="tokens",
            amount=0,
            json={"model": DECISION_MODEL, "state": about, "questions": asked},
        )
        if response.status_code != 200:
            raise unavailable()
        try:
            body = response.json()
            call.amount_in = body["usage"]["input_tokens"]
            return [float(body["answers"][number][answer]) for number in asked]
        except (ValueError, LookupError, TypeError):
            logger.warning("Sarvam answered in another shape")
            raise unavailable() from None

    async def read_page(self, jpeg: bytes, language: str) -> str:
        """The text on a photo of one page. Empty if there is none, or if Sarvam cannot open it."""
        response, call = await self._post(
            "/doc-ai/v1/job/parse",
            job="photo",
            model=PAGE_MODEL,
            unit="pages",
            amount=1,
            files={"file": ("page.jpg", jpeg, "image/jpeg")},
            data={"language": language, "output_format": "md"},
        )
        call.language = language
        if response.status_code in {400, 413, 422}:
            return ""
        if response.status_code != 201:
            raise unavailable()
        try:
            job = quote(response.json()["job_id"], safe="")
            async with asyncio.timeout(PAGE_WAIT_SECONDS):
                while True:
                    state = (await self._look(f"/doc-ai/v1/job/{job}/status", call))["status"]
                    if state in PAGE_FAILED:
                        return ""
                    if state in PAGE_READ:
                        break
                    await asyncio.sleep(PAGE_CHECK_SECONDS)
                documents = (await self._look(f"/doc-ai/v1/job/{job}/results", call))["documents"]
            blocks = [
                block
                for document in documents
                for page in document["pages"]
                for block in sorted(page["blocks"], key=lambda one: one["reading_order"])
            ]
            return "\n".join(
                block["text"] for block in blocks if block.get("layout_tag") not in NOT_THE_TEXT
            )
        except TimeoutError:
            logger.warning("Sarvam took too long to read a page")
            raise unavailable() from None
        except (ValueError, LookupError, TypeError):
            logger.warning("Sarvam answered in another shape")
            raise unavailable() from None

    async def _look(self, path: str, call: SarvamCall) -> Any:
        """See how a page is going. It is free, and must use the account that started it."""
        key = self._backup_key if call.backup else self._key
        try:
            response = await self._http.get(path, headers={"api-subscription-key": key})
        except httpx2.TransportError as error:
            logger.warning("No answer from Sarvam: %s", type(error).__name__)
            raise unavailable() from None
        if response.status_code != 200:
            logger.warning("Sarvam answered %s: %s", response.status_code, _error_code(response))
            raise unavailable()
        return response.json()

    async def speak(
        self,
        text: str,
        language: str,
        *,
        model: str,
        speaker: str,
        pace: float,
        expression: float,
    ) -> bytes:
        """Say the text out loud, as an MP3. This is our most expensive call, so save the result."""
        response, call = await self._post(
            "/text-to-speech",
            job="voice",
            model=model,
            unit="characters",
            amount=len(text),
            json={
                "text": text,
                "language_code": language,
                "model": model,
                "speaker": speaker,
                "pace": pace,
                "temperature": expression,
                "output_audio_codec": "mp3",
                "speech_sample_rate": VOICE_SAMPLE_RATE,
            },
        )
        call.language = language
        if response.status_code != 200:
            raise unavailable()
        try:
            [audio] = response.json()["audios"]
            mp3 = b64decode(audio, validate=True)
        except (ValueError, LookupError, TypeError, binascii.Error):
            mp3 = b""
        if not mp3:
            logger.warning("Sarvam sent no sound")
            raise unavailable()
        return mp3

    async def _post(
        self, path: str, *, job: Job, model: str, unit: Unit, amount: float, **body: Unpack[_Body]
    ) -> tuple[httpx2.Response, SarvamCall]:
        """Send a request. If this account cannot pay for it, the backup one does."""
        if not self._key:
            logger.warning("There is no Sarvam key. Run: make config")
            raise unavailable(retry=False)
        first_backup = monotonic() < self._use_backup_until
        keys = [first_backup, not first_backup] if self._backup_key else [False]
        for backup in keys:
            call = SarvamCall(
                job=job, model=model, fake=self.fake, unit=unit, amount_in=amount, backup=backup
            )
            response, call = await self._try_twice(call, path, body)
            if response.status_code not in CANNOT_PAY:
                break
            if backup:
                # Someone may have added credits to the first account
                self._use_backup_until = 0
            elif self._backup_key:
                logger.warning("Using the backup Sarvam key for an hour")
                self._use_backup_until = monotonic() + BACKUP_SECONDS
        return response, call

    async def _try_twice(
        self, call: SarvamCall, path: str, body: _Body
    ) -> tuple[httpx2.Response, SarvamCall]:
        """Try once more only if Sarvam cannot have done the work."""
        for last_try in (False, True):
            try:
                response = await self._send(call, path, body)
            except httpx2.TransportError as error:
                logger.warning("No answer from Sarvam: %s", type(error).__name__)
                if last_try or not isinstance(error, NEVER_ARRIVED):
                    raise unavailable() from None
            else:
                if response.status_code not in {200, 201}:
                    logger.warning(
                        "Sarvam answered %s: %s", response.status_code, _error_code(response)
                    )
                if last_try or response.status_code not in BUSY:
                    return response, call
            await asyncio.sleep(RETRY_AFTER_SECONDS)
            call = replace(call, result="stopped", milliseconds=0)
        raise AssertionError("The last try always returns or raises")

    async def _send(self, call: SarvamCall, path: str, body: _Body) -> httpx2.Response:
        """Send it once, and note how it went, even if we stop waiting for the answer."""
        usage.current().calls.append(call)
        began = perf_counter()
        try:
            key = self._backup_key if call.backup else self._key
            headers = {"api-subscription-key": key}
            response = await self._http.post(path, headers=headers, **body)
            call.result = RESULTS.get(response.status_code, "failed")
            return response
        except httpx2.TransportError as error:
            call.result = "unreachable" if isinstance(error, NEVER_ARRIVED) else "no_answer"
            raise
        finally:
            call.milliseconds = round((perf_counter() - began) * 1000)


def _error_code(response: httpx2.Response) -> str:
    """Sarvam's name for the error, or nothing if the answer has another shape."""
    try:
        return str(response.json()["error"]["code"])
    except (ValueError, KeyError, TypeError):
        return ""


def unavailable(*, retry: bool = True) -> ApiError:
    message = "Blurt can't listen or speak right now. Please try again soon."
    return ApiError(503, "sarvam_unavailable", message, retry=retry)
