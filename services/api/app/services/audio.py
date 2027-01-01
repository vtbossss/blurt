"""Getting a recording ready for Sarvam: one format, a checked length, and short parts."""

import io
import logging
import math
import os
import subprocess
import wave
from array import array
from collections.abc import Sequence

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

# Of the sentences we put together. The same as Sarvam's own sound
VOICE_RATE = 24_000
# Anything quieter than this is not a voice
QUIET = 200
# What to leave around a voice, so no letter is cut off, and how long it fades in and out
BEFORE, AFTER, FADE = (VOICE_RATE * part // 1000 for part in (20, 40, 10))
# A hundredth of a second. We look for pauses in steps of this
TICK = VOICE_RATE // 100
# Between two words of one sentence it is shorter than this, in ticks
SHORTEST_BREATH = 9
# A pause this many ticks from where we expect the end of a sentence must be one tick longer to win
DISTANCE = 7

logger = logging.getLogger(__name__)

type Sound = array[int]
# A breath inside a sound: where we expect it, from 0 to 1, and how many seconds it should be
type Breath = tuple[float, float]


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


def join(
    sounds: Sequence[bytes], pauses: Sequence[float], breaths: Sequence[Sequence[Breath]] = ()
) -> bytes:
    """One MP3 of these, equally loud, with exactly these seconds of silence between them.

    `breaths` makes the pauses inside each sound longer. This keeps the processor busy, so run it in
    a thread.
    """
    voices = [_only_the_voice(_open(sound, rate=VOICE_RATE)) for sound in sounds]
    if breaths:
        voices = [_breathe(voice, own) for voice, own in zip(voices, breaths, strict=True)]
    levels = [_loudness(voice) for voice in voices]
    level = sum(levels) / len(levels)
    whole = array("h")
    for voice, own, pause in zip(voices, levels, [0, *pauses], strict=True):
        whole.extend(array("h", bytes(SAMPLE_BYTES * int(pause * VOICE_RATE))))
        change = level / own if own else 1
        whole.extend(max(-32768, min(32767, round(value * change))) for value in voice)
    result = subprocess.run(
        [
            *("ffmpeg", "-loglevel", "quiet", "-threads", "1"),
            *("-f", "s16le", "-ar", str(VOICE_RATE), "-ac", "1", "-i", "pipe:0"),
            *("-b:a", "96k", "-f", "mp3", "pipe:1"),
        ],
        input=whole.tobytes(),
        stdout=subprocess.PIPE,
        timeout=FFMPEG_TIMEOUT_SECONDS,
        check=True,
    )
    return result.stdout


def _only_the_voice(sound: Sound) -> Sound:
    """Without the silence around it."""
    loud = [place for place in range(0, len(sound), TICK) if _is_loud(sound, place)]
    if not loud:
        return sound
    return _faded(sound[max(0, loud[0] - BEFORE) : loud[-1] + TICK + AFTER])


def _is_loud(sound: Sound, place: int) -> bool:
    return sum(map(abs, sound[place : place + TICK])) > QUIET * TICK


def _faded(voice: Sound) -> Sound:
    """Without this, it can click where it starts and ends."""
    for place in range(min(FADE, len(voice))):
        voice[place] = voice[place] * place // FADE
        voice[-1 - place] = voice[-1 - place] * place // FADE
    return voice


def _breathe(voice: Sound, breaths: Sequence[Breath]) -> Sound:
    """The same voice, with a longer pause at the end of each sentence."""
    found = _find_breaths(voice, [where for where, _ in breaths])
    whole = array("h")
    start = 0
    for (began, ended), (_, wanted) in zip(found, breaths, strict=False):
        middle = (began + ended) // 2
        whole.extend(_faded(voice[start:middle]))
        missing = int(wanted * VOICE_RATE) - (ended - began)
        whole.extend(array("h", bytes(SAMPLE_BYTES * max(0, missing))))
        start = middle
    whole.extend(_faded(voice[start:]))
    return whole


def _find_breaths(voice: Sound, expected: Sequence[float]) -> list[tuple[int, int]]:
    """Which pauses are the ends of sentences: long ones, near where the letters say, in order.
    None if there are too few. Then it is better to change nothing.
    """
    pauses: list[tuple[int, int]] = []
    began = None
    for place in range(0, len(voice), TICK):
        if not _is_loud(voice, place):
            began = place if began is None else began
        else:
            if began and place - began >= SHORTEST_BREATH * TICK:
                pauses.append((began, place))
            began = None
    # The best choice for the sentences so far, for each pause that could be the last of them
    best: list[tuple[float, list[tuple[int, int]]]] = [(0, [])]
    for where in expected:
        next_best = []
        for pause in pauses:
            before = [(score, chosen) for score, chosen in best if not chosen or chosen[-1] < pause]
            if before:
                score, chosen = max(before, key=lambda choice: choice[0])
                away = abs((pause[0] + pause[1]) / 2 - where * len(voice))
                score += (pause[1] - pause[0] - away / DISTANCE) / TICK
                next_best.append((score, [*chosen, pause]))
        best = next_best
        if not best:
            return []
    return max(best, key=lambda choice: choice[0])[1]


def _loudness(voice: Sound) -> float:
    spoken = [value for value in voice if abs(value) > QUIET]
    return math.sqrt(math.sumprod(spoken, spoken) / len(spoken)) if spoken else 0


def _open(recording: bytes, *, stop_after: int | None = None, rate: int = RATE) -> Sound:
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
                *(("-t", str(stop_after)) if stop_after else ()),
                *("-ac", "1", "-ar", str(rate), "-f", "s16le", "pipe:1"),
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
