import subprocess
from array import array
from pathlib import Path

import pytest

from app.core.errors import ApiError
from app.services import audio
from app.services.audio import LONGEST_PART, RATE, SHORTEST_PART, Sound, prepare, split, to_wav
from tests.sounds import hum, recording, silence


def seconds(sound: Sound) -> float:
    return len(sound) / RATE


def joined(parts: list[Sound]) -> Sound:
    return sum(parts, array("h"))


def convert(tmp_path: Path, name: str, *options: str) -> bytes:
    """Save a made-up recording the way a phone or browser would."""
    source, result = tmp_path / "source.wav", tmp_path / name
    source.write_bytes(recording(3))
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", source, *options, result], check=True)
    return result.read_bytes()


@pytest.mark.parametrize(
    ("name", "options"),
    [
        ("phone.m4a", ["-c:a", "aac", "-ar", "44100", "-ac", "2"]),
        # Chrome writes the file as it records, so the length is missing from it
        ("chrome.webm", ["-c:a", "libopus", "-ar", "48000", "-live", "1"]),
        ("firefox.ogg", ["-c:a", "libopus", "-ar", "48000"]),
        ("safari.mp4", ["-c:a", "aac", "-movflags", "frag_keyframe+empty_moov"]),
        ("file.mp3", ["-ar", "44100"]),
        ("file.wav", ["-ar", "48000", "-ac", "2"]),
    ],
    ids=["phone", "chrome", "firefox", "safari", "mp3", "stereo wav"],
)
def test_recordings_from_any_device_open(tmp_path: Path, name: str, options: list[str]) -> None:
    [sound] = prepare(convert(tmp_path, name, *options), max_seconds=60)

    assert seconds(sound) == pytest.approx(3, abs=0.1)
    assert max(sound) > 5000


def test_a_cut_off_recording_keeps_what_is_there(tmp_path: Path) -> None:
    whole = convert(tmp_path, "chrome.webm", "-c:a", "libopus")

    [sound] = prepare(whole[: len(whole) // 2], max_seconds=60)

    assert 1 < seconds(sound) < 2


@pytest.mark.parametrize(
    "file",
    [b"", b"not audio"],
    ids=["empty", "text"],
)
def test_other_files_are_refused(file: bytes) -> None:
    with pytest.raises(ApiError) as error:
        prepare(file, max_seconds=60)

    assert error.value.code == "audio_unreadable"


def test_only_formats_on_our_list_open(tmp_path: Path) -> None:
    """ffmpeg can open this one. We refuse it, and playlists that point to other files."""
    broadcast = convert(tmp_path, "sound.ts", "-c:a", "aac")

    with pytest.raises(ApiError) as error:
        prepare(broadcast, max_seconds=60)

    assert error.value.code == "audio_unreadable"


def test_a_picture_is_refused(tmp_path: Path) -> None:
    picture = tmp_path / "cover.png"
    make = ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=16x16"]
    subprocess.run([*make, "-frames:v", "1", picture], check=True)

    with pytest.raises(ApiError) as error:
        prepare(picture.read_bytes(), max_seconds=60)

    assert error.value.code == "audio_unreadable"


@pytest.mark.parametrize("length", [59, 60, 60.9])
def test_recordings_up_to_the_limit_are_fine(length: float) -> None:
    assert seconds(joined(prepare(recording(length), max_seconds=60))) == pytest.approx(length)


@pytest.mark.parametrize("length", [61.1, 600])
def test_longer_recordings_are_refused(length: float) -> None:
    with pytest.raises(ApiError) as error:
        prepare(recording(length), max_seconds=60)

    assert error.value.code == "audio_too_long"


@pytest.mark.parametrize(
    ("limit", "words"), [(60, "1 minute"), (180, "3 minutes"), (90, "90 seconds")]
)
def test_the_message_names_the_limit(limit: int, words: str) -> None:
    assert audio.too_long(limit).message == f"Keep recordings under {words}."


def test_a_short_recording_stays_whole() -> None:
    sound = hum(29.5)

    assert split(sound) == [sound]


def test_it_cuts_at_the_pause() -> None:
    parts = split(hum(17) + silence(0.6) + hum(20))

    assert len(parts) == 2
    assert 17 < seconds(parts[0]) < 17.6


def test_a_short_gap_between_words_is_not_a_pause() -> None:
    parts = split(hum(15) + silence(0.1) + hum(5) + silence(0.6) + hum(15))

    assert 20.1 < seconds(parts[0]) < 20.7


def test_it_finds_the_pause_in_a_noisy_room() -> None:
    noise = array("h", [value // 6 for value in hum(0.6, pitch=90)])

    parts = split(hum(17) + noise + hum(20))

    assert 17 < seconds(parts[0]) < 17.6


def test_a_pause_near_the_end_does_not_leave_a_tiny_part() -> None:
    parts = split(hum(28) + silence(0.6) + hum(2))

    assert all(len(part) >= SHORTEST_PART for part in parts)


@pytest.mark.parametrize("length", [29.6, 30, 39.9, 59, 59.1, 88.5, 180])
def test_parts_are_never_too_long_or_too_short(length: float) -> None:
    """Even if nobody stops for breath."""
    sound = hum(length)

    parts = split(sound)

    assert len(parts) > 1
    assert all(SHORTEST_PART <= len(part) <= LONGEST_PART for part in parts)
    assert joined(parts) == sound


def test_wav_is_what_sarvam_likes_best() -> None:
    assert prepare(to_wav(hum(2)), max_seconds=60) == [hum(2)]
