"""Turning a recording into text."""

import asyncio
from collections import Counter
from collections.abc import Sequence
from contextlib import AbstractAsyncContextManager, nullcontext
from uuid import UUID

from app.clients.sarvam import Sarvam, Transcript
from app.core.errors import ApiError
from app.repositories.database import Sessions
from app.services import audio
from app.services.limits import SpeechLimits, count_speech
from app.services.recordings import HeardParts


async def transcribe(
    sarvam: Sarvam,
    sessions: Sessions,
    limits: SpeechLimits,
    reader_id: UUID,
    address: str,
    recording: bytes,
    max_seconds: int,
    *,
    heard: HeardParts,
    hints: Sequence[str] = (),
) -> Transcript:
    """Fails if any part fails, but adds the others to `heard`. A second try skips those."""
    parts = await asyncio.to_thread(audio.prepare, recording, max_seconds)

    async def hear(number: int) -> None:
        part = parts[number]
        heard[number] = await sarvam.transcribe(audio.to_wav(part), audio.seconds(part), hints)

    left = [number for number in range(len(parts)) if number not in heard]
    counted: AbstractAsyncContextManager[None]
    if sarvam.fake or not left:
        # Free, so there is nothing to count
        counted = nullcontext()
    else:
        seconds = sum(audio.seconds(parts[number]) for number in left)
        counted = count_speech(sessions, limits, reader_id, address, seconds)
    async with counted:
        # Wait for every part, even after one fails. Sarvam charges for them, so keep their text
        results = await asyncio.gather(*map(hear, left), return_exceptions=True)
    for problem in results:
        if problem:
            raise problem

    texts = []
    spoken: Counter[str] = Counter()
    for number, part in enumerate(parts):
        words = heard[number]
        if words.text:
            texts.append(words.text)
            if words.language:
                spoken[words.language] += len(part)
    if not texts:
        raise ApiError(422, "no_speech", "We couldn't hear you.")
    # People switch languages while they talk. Use the one they spoke for longest
    language = spoken.most_common(1)[0][0] if spoken else None
    return Transcript(text=" ".join(texts), language=language)
