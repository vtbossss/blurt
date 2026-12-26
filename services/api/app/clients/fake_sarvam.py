"""A stand-in for Sarvam with ready-made answers. Free, and works offline.

It replaces only the network, so our real client code still runs.
"""

import hashlib

import httpx2

from app.clients.sarvam import Sarvam

# Made-up thoughts about made-up books, written the way Saaras writes: English words stay in
# English, and the rest is in native script
SPEECH = [
    ("hi-IN", "मुझे उसके भाई पे भरोसा नहीं है। वो कुछ छुपा रहा है, और ending ने मुझे shock कर दिया।"),
    ("ta-IN", "இந்த chapter ரொம்ப நல்லா இருந்தது. அவன் ஏன் பொய் சொன்னான்னு எனக்கு புரியல."),
    ("ml-IN", "ഈ കഥ എനിക്ക് ഒരുപാട് ഇഷ്ടമായി. അവസാനം വായിച്ചപ്പോൾ ഞാൻ കരഞ്ഞു."),
    ("bn-IN", "গল্পটা খুব সুন্দর, কিন্তু শেষটা আমাকে কাঁদিয়ে দিল।"),
    ("en-IN", "I don't trust the lawyer. He knew about the letter all along."),
]


def create_fake_sarvam() -> Sarvam:
    return Sarvam("fake", transport=httpx2.MockTransport(_answer))


def _answer(request: httpx2.Request) -> httpx2.Response:
    if request.url.path != "/speech-to-text":
        raise NotImplementedError(f"The fake Sarvam has no answer for {request.url.path} yet")
    language, text = SPEECH[_number_for(request) % len(SPEECH)]
    return httpx2.Response(
        200, json={"request_id": "fake", "transcript": text, "language_code": language}
    )


def _number_for(request: httpx2.Request) -> int:
    """The same recording always gives the same number, so it always gets the same answer."""
    # The boundary between form fields is random each time, so leave it out
    boundary = request.headers["content-type"].partition("boundary=")[2].encode()
    return int.from_bytes(hashlib.sha256(request.content.replace(boundary, b"")).digest())
