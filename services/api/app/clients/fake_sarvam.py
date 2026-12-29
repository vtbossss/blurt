"""A stand-in for Sarvam with ready-made answers. Free, and works offline.

It replaces only the network, so our real client code still runs.
"""

import asyncio
import hashlib
import json
import re
from base64 import b64encode
from functools import partial
from pathlib import Path
from typing import Any, get_args

import httpx2

from app.clients.sarvam import TIMEOUT, Sarvam
from app.core.settings import FakeAnswer
from app.schemas.entries import Mood

# Made-up thoughts about made-up books, written the way Saaras writes: English words stay in
# English, and the rest is in native script
SPEECH = [
    ("hi-IN", "मुझे उसके भाई पे भरोसा नहीं है। वो कुछ छुपा रहा है, और ending ने मुझे shock कर दिया।"),
    ("ta-IN", "இந்த chapter ரொம்ப நல்லா இருந்தது. அவன் ஏன் பொய் சொன்னான்னு எனக்கு புரியல."),
    ("ml-IN", "ഈ കഥ എനിക്ക് ഒരുപാട് ഇഷ്ടമായി. അവസാനം വായിച്ചപ്പോൾ ഞാൻ കരഞ്ഞു."),
    ("bn-IN", "গল্পটা খুব সুন্দর, কিন্তু শেষটা আমাকে কাঁদিয়ে দিল।"),
    ("en-IN", "I don't trust the lawyer. He knew about the letter all along."),
]


# The same thoughts, for readers who like English letters
IN_ENGLISH_LETTERS = {
    SPEECH[0][1]: "Mujhe uske bhai pe bharosa nahi hai. Wo kuch chhupa raha hai, aur ending ne "
    "mujhe shock kar diya.",
    SPEECH[1][1]: "Indha chapter romba nalla irundhadhu. Avan yen poi sonnaannu enakku puriyala.",
    SPEECH[2][1]: "Ee kadha enikku orupaadu ishtamaayi. Avasaanam vaayichappol njaan karanju.",
    SPEECH[3][1]: "Golpota khub sundor, kintu sheshta amake kandiye dilo.",
}

NAMES = {"hi-IN": "Hindi", "ta-IN": "Tamil", "ml-IN": "Malayalam", "bn-IN": "Bengali"}

ENDING = re.compile(r"ending|the end|died|dies|मर|अंत")
# Words that make the fake say yes, with a part of our question. So on a laptop, anyone can see what
# the app does with "You are stupid", "My neighbour Ravi is ill" or "Buy now"
SAYS_YES = {
    "offend": re.compile(r"stupid", re.IGNORECASE),
    "private details": re.compile(r"my neighbour", re.IGNORECASE),
    "an advert": re.compile(r"buy now", re.IGNORECASE),
    "spoil": ENDING,
}

# What a book teaches, and not only what happens in it
IDEA = re.compile(r"\b(habits?|idea|explains|teaches)\b", re.IGNORECASE)
# Any photo of a page has this summary of a made-up book. Say one of these sentences in an entry to
# see "You got". With "It is not true that" before it, it is "One thing to look at again"
PAGE = [
    "Small steps are easier to repeat than big ones.",
    "Rest is a part of learning.",
    "Teaching someone else shows you what you do not know yet.",
]

# A few soft notes instead of a voice, so nobody takes it for a real recap
VOICE = b64encode((Path(__file__).parent / "fake_voice.mp3").read_bytes()).decode()

MOODS: tuple[Mood, ...] = get_args(Mood)

# The same codes as the real one
ERRORS = {"busy": (503, "model_overloaded"), "no_credits": (402, "insufficient_quota_error")}


def create_fake_sarvam(answer: FakeAnswer = "speech") -> Sarvam:
    return Sarvam("fake", transport=httpx2.MockTransport(partial(_answer, answer)), fake=True)


async def _answer(answer: FakeAnswer, request: httpx2.Request) -> httpx2.Response:
    if answer == "unreachable":
        raise httpx2.ConnectError("The fake Sarvam is pretending to be down")
    if answer == "slow":
        # As long as we would really wait, so we can see what the app shows meanwhile
        await asyncio.sleep(TIMEOUT.read or 0)
        raise httpx2.ReadTimeout("The fake Sarvam is pretending to be slow")
    if answer in ERRORS:
        status, code = ERRORS[answer]
        return httpx2.Response(status, json={"error": {"code": code, "message": "Pretending"}})
    if request.url.path == "/v2/chat/completions":
        return _chat(answer, json.loads(request.content))
    if request.url.path == "/v2/systemone":
        # Everything matters the same, and only a few words get a yes
        asked = json.loads(request.content)["questions"]
        answers = {
            number: {"score": 1.0, "noul": _yes(question["instructions"])}
            for number, question in asked.items()
        }
        if about := _told(json.loads(request.content)):
            answers = {n: one | {"noul": float(n == about)} for n, one in answers.items()}
        for number, sure in _compared(json.loads(request.content)).items():
            answers[number]["noul"] = sure
        usage = {"input_tokens": len(request.content) // 3, "output_tokens": 0}
        return httpx2.Response(200, json={"answers": answers, "usage": usage})
    if request.url.path == "/text-to-speech":
        return httpx2.Response(200, json={"request_id": "fake", "audios": [VOICE]})
    if request.url.path == "/doc-ai/v1/job/parse":
        return httpx2.Response(201, json={"job_id": "fake", "status": "pending"})
    if request.url.path == "/doc-ai/v1/job/fake/status":
        return httpx2.Response(200, json={"job_id": "fake", "status": "completed"})
    if request.url.path == "/doc-ai/v1/job/fake/results":
        blocks = [
            {"text": text, "layout_tag": "paragraph", "reading_order": place}
            for place, text in enumerate(PAGE, 1)
        ]
        return httpx2.Response(200, json={"documents": [{"pages": [{"blocks": blocks}]}]})
    if request.url.path != "/speech-to-text":
        raise NotImplementedError(f"The fake Sarvam has no answer for {request.url.path} yet")
    if answer == "silence":
        return httpx2.Response(
            200, json={"request_id": "fake", "transcript": "", "language_code": None}
        )
    language, text = SPEECH[_number_for(request) % len(SPEECH)]
    return httpx2.Response(
        200, json={"request_id": "fake", "transcript": text, "language_code": language}
    )


def _yes(question: str) -> float:
    ask, _, thought = question.partition("The thought: ")
    if " this part of the book: " in question:
        # It has no words of the reader, and is only asked after _event() found one
        return 0.0
    return float(any(part in ask and words.search(thought) for part, words in SAYS_YES.items()))


def _chat(answer: FakeAnswer, asked: dict[str, Any]) -> httpx2.Response:
    text = asked["messages"][-1]["content"]
    words = text.partition("\n\n")[2]
    if asked["response_format"]["json_schema"]["name"] == "language":
        return _chat_answer(asked, {"language": _language(words)})
    if asked["response_format"]["json_schema"]["name"] == "chapter":
        said = re.search(r"chapter (\d+)", words, re.IGNORECASE)
        return _chat_answer(asked, {"chapter": int(said[1]) if said else None})
    if asked["response_format"]["json_schema"]["name"] == "story":
        return _chat_answer(asked, {"event": _event(text)})
    if asked["response_format"]["json_schema"]["name"] == "progress":
        return _chat_answer(asked, _progress(words))
    if asked["response_format"]["json_schema"]["name"] == "page":
        return _chat_answer(asked, {"ideas": _sentences(words)})
    if asked["response_format"]["json_schema"]["name"] == "ideas":
        # The same made-up ones for each book. Nothing is copied from the real page
        return _chat_answer(asked, {"kind": "teaches", "ideas": PAGE})
    if asked["response_format"]["json_schema"]["name"] == "words":
        # Still in English, because it cannot translate
        texts = re.findall(r"^\d+\. (.*)$", words, re.MULTILINE)
        return _chat_answer(asked, dict(zip(_names(asked), texts, strict=True)))
    if asked["response_format"]["json_schema"]["name"] == "question":
        note, question = _names(asked)
        return _chat_answer(asked, {note: 1, question: "Why did this stay with you?"})
    if answer == "no_takeaways":
        return httpx2.Response(500, json={"error": {"code": "internal_server_error"}})
    if asked["response_format"]["json_schema"]["name"] == "script":
        texts = [_in_english_letters(text) for text in json.loads(words)]
        return _chat_answer(asked, {"texts_in_roman_script": texts})
    if asked["response_format"]["json_schema"]["name"] == "recap":
        return _chat_answer(asked, _recap(asked, words))
    # The reader's own sentences. No AI, but right in every language
    notes = [
        {"note": one, "about": "book", "kind": "idea" if IDEA.search(one) else "event"}
        for one in _sentences(words)
    ]
    mood = MOODS[hashlib.sha256(words.encode()).digest()[0] % len(MOODS)]
    return _chat_answer(asked, {"notes": notes, "mood": mood})


def _event(text: str) -> int | None:
    """Only an event that they tell in exactly our words, such as "Hori dreams of having a cow"."""
    events, _, words = text.partition("What they said:")
    found = re.findall(r"^(\d+)\. (.*)$", events, re.MULTILINE)
    return next((int(n) for n, what in found if what.lower() in words.lower()), None)


def _told(asked: dict[str, Any]) -> str | None:
    """The same, for the question about each event."""
    for number, question in asked["questions"].items():
        _, _, what = question["instructions"].partition(' this part of the book: "')
        if what and what.removesuffix('"?').lower() in str(asked["state"]).lower():
            return str(number)
    return None


def _compared(asked: dict[str, Any]) -> dict[str, float]:
    """Which ideas of a book they tell, only in exactly our words."""
    said = str(asked["state"]).lower()
    answers = {}
    for number, question in asked["questions"].items():
        ask, _, idea = question["instructions"].partition(': "')
        idea = idea.removesuffix('"?').rstrip(".").lower()
        reverse = f"it is not true that {idea}"
        if "claims the reverse" in ask:
            answers[number] = float(reverse in said)
        elif "tell this point" in ask:
            answers[number] = float(idea in said.replace(reverse, ""))
        elif "the book itself makes this point" in ask:
            answers[number] = 1.0
    return answers


def _names(asked: dict[str, Any]) -> list[str]:
    """What the answer must be called."""
    return list(asked["response_format"]["json_schema"]["schema"]["properties"])


def _progress(words: str) -> dict[str, int | None]:
    """Only these, in English: "page 45", "page 45 of 210", "halfway" and "finished the book"."""
    page = re.search(r"page (\d+)(?: of (\d+))?", words, re.IGNORECASE)
    shares = {"halfway": 50, "finished the book": 100}
    return {
        "page": int(page[1]) if page else None,
        "pages": int(page[2]) if page and page[2] else None,
        "percent": next((share for said, share in shares.items() if said in words.lower()), None),
    }


def _language(words: str) -> str:
    """English, unless it finds a few words of the made-up thoughts above. So "mujhe" is Hindi."""
    typed = set(re.findall(r"\w+", words.lower()))
    for language, own_script in SPEECH:
        thought = f"{own_script} {IN_ENGLISH_LETTERS.get(own_script, '')}".lower()
        known = set(re.findall(r"\w+", thought)) - {"chapter", "ending", "shock"}
        if language in NAMES and typed & known:
            return NAMES[language]
    return "English"


def _recap(asked: dict[str, Any], words: str) -> dict[str, str]:
    """The reader's own notes."""
    parts = asked["response_format"]["json_schema"]["schema"]["properties"]
    if any(name.startswith("part_") for name in parts):
        # A whole book: each part has its own notes, so take the first of each
        notes = re.findall(r"^Note.*\n- (.*)$", words, re.MULTILINE)
    else:
        notes = re.findall(r"^- (.*)$", words, re.MULTILINE)
    return dict(zip(parts, notes, strict=False))


def _in_english_letters(text: str) -> str:
    for own_script, english_letters in IN_ENGLISH_LETTERS.items():
        both = zip(_sentences(own_script), _sentences(english_letters), strict=True)
        for sentence, rewritten in both:
            text = text.replace(sentence, rewritten)
    return text


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?।])\s+", text) if part.strip()]


def _chat_answer(asked: dict[str, Any], answer: dict[str, Any]) -> httpx2.Response:
    text = asked["messages"][-1]["content"]
    content = json.dumps(answer, ensure_ascii=False)
    return httpx2.Response(
        200,
        json={
            "choices": [{"finish_reason": "stop", "message": {"content": content}}],
            "usage": {"prompt_tokens": len(text) // 3, "completion_tokens": len(content) // 3},
        },
    )


def _number_for(request: httpx2.Request) -> int:
    """The same recording always gives the same number, so it always gets the same answer."""
    # The boundary between form fields is random each time, so leave it out
    boundary = request.headers["content-type"].partition("boundary=")[2].encode()
    return int.from_bytes(hashlib.sha256(request.content.replace(boundary, b"")).digest())
