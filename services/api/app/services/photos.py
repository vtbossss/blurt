"""Getting a photo of a page ready for Sarvam."""

import logging
import os
import subprocess

from app.core.errors import ApiError

MAX_BYTES = 10 * 1024 * 1024
# Only real pictures. Others, such as playlists, can make ffmpeg open more files
FORMATS = "jpeg_pipe,png_pipe,webp_pipe"
STARTS = (b"\xff\xd8\xff", b"\x89PNG\r\n\x1a\n")
# Small print is still easy to read, and the file is far smaller than the one from a phone
LONGEST_SIDE = 2400
TIMEOUT_SECONDS = 20
# More than any phone takes. A tiny file can claim to be a huge picture, to fill our memory
MOST_PIXELS = 120_000_000

logger = logging.getLogger(__name__)


def tidy(photo: bytes) -> bytes:
    """The same picture as a new JPEG, without where and when it was taken.

    This keeps the processor busy, so run it in a thread.
    """
    if not (photo.startswith(STARTS) or (photo[:4] == b"RIFF" and photo[8:12] == b"WEBP")):
        raise unreadable()
    size = f"min({LONGEST_SIDE},iw)"
    height = f"min({LONGEST_SIDE},ih)"
    scale = f"scale=w='{size}':h='{height}':force_original_aspect_ratio=decrease"
    # This file is only in memory, and is gone as soon as we close it
    with open(os.memfd_create("photo"), "wb") as file:
        file.write(photo)
        file.flush()
        try:
            result = subprocess.run(
                [
                    *("ffmpeg", "-nostdin", "-loglevel", "quiet", "-threads", "1"),
                    *("-protocol_whitelist", "file", "-format_whitelist", FORMATS),
                    *("-max_pixels", str(MOST_PIXELS)),
                    *("-i", f"/proc/self/fd/{file.fileno()}", "-map", "0:v:0", "-frames:v", "1"),
                    *("-vf", scale, "-map_metadata", "-1", "-pix_fmt", "yuvj420p", "-q:v", "3"),
                    *("-f", "mjpeg", "pipe:1"),
                ],
                stdout=subprocess.PIPE,
                pass_fds=[file.fileno()],
                timeout=TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            logger.warning("ffmpeg took too long for a photo")
            raise unreadable() from None
    if result.returncode or not result.stdout:
        logger.warning("ffmpeg could not open a photo. It ended with %s", result.returncode)
        raise unreadable()
    return result.stdout


def unreadable() -> ApiError:
    return ApiError(
        422, "photo_unreadable", "We couldn't read that page. Try a sharper photo, with more light."
    )


def too_large() -> ApiError:
    return ApiError(413, "photo_too_large", "That photo is too large. Keep it under 10 MB.")
