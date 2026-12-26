"""Made-up sounds, so no test needs a real voice."""

import math
from array import array

from app.services.audio import RATE, Sound, to_wav


def hum(seconds: float, pitch: int = 220) -> Sound:
    """A steady tone. It stands in for someone talking without a break."""
    second = array("h", (int(9000 * math.sin(math.tau * pitch * n / RATE)) for n in range(RATE)))
    return (second * math.ceil(seconds))[: int(seconds * RATE)]


def silence(seconds: float) -> Sound:
    return array("h", bytes(2 * int(seconds * RATE)))


def recording(seconds: float = 1, pitch: int = 220) -> bytes:
    return to_wav(hum(seconds, pitch))
