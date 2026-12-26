"""Turning a recording into text."""

import asyncio
from collections import Counter

from app.clients.sarvam import Sarvam, Transcript
from app.core.errors import ApiError
from app.services import audio


async def transcribe(sarvam: Sarvam, recording: bytes, max_seconds: int) -> Transcript:
    parts = await asyncio.to_thread(audio.prepare, recording, max_seconds)
    try:
        # If one part fails, the group stops the others, so they do not try again for nothing
        async with asyncio.TaskGroup() as group:
            tasks = [
                group.create_task(sarvam.transcribe(audio.to_wav(part), audio.seconds(part)))
                for part in parts
            ]
    except ExceptionGroup as errors:
        raise errors.exceptions[0] from None

    texts = []
    spoken: Counter[str] = Counter()
    for part, task in zip(parts, tasks, strict=True):
        heard = task.result()
        if heard.text:
            texts.append(heard.text)
            if heard.language:
                spoken[heard.language] += len(part)
    if not texts:
        raise ApiError(422, "no_speech", "We couldn't hear you.")
    # People switch languages while they talk. Use the one they spoke for longest
    language = spoken.most_common(1)[0][0] if spoken else None
    return Transcript(text=" ".join(texts), language=language)
