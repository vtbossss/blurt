"""Getting a recording ready for Sarvam: one format, a checked length, and short parts."""

import io
import logging
import os
import subprocess
import wave
from array import array

from app.core.errors import ApiError

# What Saaras hears best: 16,000 samples a second, one channel, 16 bits each
RATE = 16_000
SAMPLE_BYTES = 2

# Sarvam takes up to 30 seconds at a time, so stay a little under
LONGEST_PART = int(29.5 * RATE)
# A very short part gives Saaras too little to go on
SHORTEST_PART = 10 * RATE

# A gap between words is shorter than this, so we do not mistake one for a pause
PAUSE = RATE * 3 // 10
STEP = RATE // 50

# A recording that the app stopped exactly at the limit can come out slightly longer
EXTRA_SECONDS = 1
FFMPEG_TIMEOUT_SECONDS = 20

# Only real audio files. Others, such as playlists, can make ffmpeg open more files
FORMATS = "mov,matroska,ogg,wav,mp3,aac,flac,amr,aiff,caf,asf"

logger = logging.getLogger(__name__)

type Sound = array[int]


def prepare(recording: bytes, max_seconds: int) -> list[Sound]:
    """Open any recording, refuse it if it is too long, and cut it into parts.

    This keeps the processor busy, so run it in a thread.
    """
    if not recording:
        raise ApiError(422, "audio_unreadable", "That recording is empty.")
    longest = max_seconds + EXTRA_SECONDS
    # One second over is enough to know it is too long, so never open more than that
    sound = _open(recording, stop_after=longest + 1)
    if len(sound) > longest * RATE:
        raise too_long(max_seconds)
    return split(sound)


def too_long(max_seconds: int) -> ApiError:
    minutes, seconds = divmod(max_seconds, 60)
    if seconds:
        limit = f"{max_seconds} seconds"
    else:
        limit = "1 minute" if minutes == 1 else f"{minutes} minutes"
    return ApiError(413, "audio_too_long", f"Keep recordings under {limit}.")


def split(sound: Sound) -> list[Sound]:
    """Cut at pauses, so no word is chopped in half. Nothing is left out or repeated."""
    parts = []
    start = 0
    while len(sound) - start > LONGEST_PART:
        latest = min(start + LONGEST_PART, len(sound) - SHORTEST_PART)
        cut = _quietest_moment(sound, start + SHORTEST_PART, latest)
        parts.append(sound[start:cut])
        start = cut
    parts.append(sound[start:])
    return parts


def seconds(sound: Sound) -> float:
    return len(sound) / RATE


def length(recording: bytes, longest: int) -> float:
    """How many seconds a recording plays for."""
    return seconds(_open(recording, stop_after=longest))


def to_wav(sound: Sound) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(SAMPLE_BYTES)
        wav.setframerate(RATE)
        wav.writeframes(sound.tobytes())
    return file.getvalue()


def _open(recording: bytes, *, stop_after: int) -> Sound:
    # Phones can put the index at the end of the file, so ffmpeg has to be able to jump
    # around in it. This file is only in memory, and is gone as soon as we close it.
    with open(os.memfd_create("recording"), "wb") as file:
        file.write(recording)
        file.flush()
        result = subprocess.run(
            [
                *("ffmpeg", "-nostdin", "-loglevel", "quiet", "-threads", "1"),
                *("-protocol_whitelist", "file", "-format_whitelist", FORMATS),
                *("-i", f"/proc/self/fd/{file.fileno()}", "-map", "0:a:0"),
                *("-t", str(stop_after), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "pipe:1"),
            ],
            stdout=subprocess.PIPE,
            pass_fds=[file.fileno()],
            timeout=FFMPEG_TIMEOUT_SECONDS,
            check=False,
        )
    # A recording that was cut off still has sound in it. Use what is there
    if not result.stdout:
        logger.warning("ffmpeg found no sound in a recording. It ended with %s", result.returncode)
        raise ApiError(422, "audio_unreadable", "We couldn't open that recording.")
    return array("h", result.stdout)


def _quietest_moment(sound: Sound, first: int, last: int) -> int:
    """The middle of the quietest pause between two places."""
    area = sound[first - PAUSE // 2 : last + PAUSE // 2]
    loudness = [
        sum(map(abs, area[place : place + STEP])) for place in range(0, len(area) - STEP + 1, STEP)
    ]
    steps = PAUSE // STEP
    pauses = [sum(loudness[place : place + steps]) for place in range(len(loudness) - steps + 1)]
    return first + pauses.index(min(pauses)) * STEP
