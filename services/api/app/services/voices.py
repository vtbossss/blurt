"""The voices that speak a recap. To try a better one, change its name here.

Recaps that are already saved keep the voice they have. Every voice works with only one model, so
the model is here too. Use only models that Sarvam has released, because this repo is public.
"""

from dataclasses import dataclass
from typing import Literal

from app.clients.sarvam import Sarvam

MODEL = "bulbul:v4-flash"

type Voice = Literal["woman", "man"]


@dataclass(frozen=True)
class Pair:
    woman: str
    man: str


VOICES = {
    # Chosen by ear
    "en-IN": Pair(woman="aparna_en_companion", man="sarang_en_narration"),
    "hi-IN": Pair(woman="roopa_hi_companion", man="anand_hi_documentary"),
    # Only chosen from Sarvam's list. Nobody has listened to these yet
    "bn-IN": Pair(woman="roopa_bn_conversational", man="arnab_bn_conversation"),
    "gu-IN": Pair(woman="pooja_gu_conversational", man="bhavik_gu_conversation"),
    "kn-IN": Pair(woman="chaitra_kn_narration", man="prajwal_kn_narration"),
    "ml-IN": Pair(woman="anagha_ml_companion", man="midhun_ml_companion"),
    "mr-IN": Pair(woman="mrunal_mr_narration", man="soham_mr_narration"),
    "od-IN": Pair(woman="barsha_or_stories", man="debasish_or_narration"),
    "pa-IN": Pair(woman="harpreet_pa_narration", man="anand_pa_conversation"),
    "ta-IN": Pair(woman="meenakshi_ta_narration", man="gokul_ta_narration"),
    "te-IN": Pair(woman="lavanya_te_narration", man="tarun_te_narration"),
}

# Voices from before, because saved recaps still have them
USED_BEFORE: dict[str, Voice] = {
    "aditi_en_stories": "woman",
    "shubh_hi_stories_mixed": "man",
}

# How many letters the slower of the two voices says in a second, measured on Dec 27, 2026. After
# changing a voice, measure it again: letters divided by the length of a clip
LETTERS_PER_SECOND = {
    "bn-IN": 12.3,
    "en-IN": 14.0,
    "gu-IN": 12.5,
    "hi-IN": 15.3,
    "kn-IN": 12.1,
    "ml-IN": 16.1,
    "mr-IN": 14.4,
    "od-IN": 11.5,
    "pa-IN": 14.7,
    "ta-IN": 14.8,
    "te-IN": 12.7,
}


@dataclass(frozen=True)
class Delivery:
    # 1 is the voice's own speed
    pace: float
    # Higher sounds livelier, but too high can sound odd. 0.6 is Sarvam's own choice. A little lower
    # keeps the sentences of a recap alike, because each is spoken on its own
    expression: float


NORMAL = Delivery(pace=0.97, expression=0.5)
GENTLE = Delivery(pace=0.92, expression=0.5)
LIVELY = Delivery(pace=1.02, expression=0.6)
# Only a little, chosen by ear. The other moods sound normal
DELIVERIES = {
    "sad": GENTLE,
    "calm": GENTLE,
    "romantic": GENTLE,
    "tense": LIVELY,
    "happy": LIVELY,
    "funny": LIVELY,
}


def letters_in(seconds: float, language: str, mood: str) -> int:
    """About how many letters fit in this time. Measuring the sound itself is too late: by then
    we have paid for it.
    """
    pace = DELIVERIES.get(mood, NORMAL).pace
    return int(seconds * LETTERS_PER_SECOND[language] * min(pace / NORMAL.pace, 1))


def speaker(language: str, voice: Voice | None = None) -> str:
    """A woman's voice, unless the reader chose a man's."""
    pair = VOICES[language]
    return pair.man if voice == "man" else pair.woman


def wanted(choice: str | None) -> Voice:
    """Who speaks, from the reader's setting. A woman until they choose."""
    return "man" if choice == "man" else "woman"


def kind(speaker: str | None) -> Voice | None:
    """If this is a woman's or a man's voice, or nothing if we do not know it."""
    for pair in VOICES.values():
        if speaker == pair.woman:
            return "woman"
        if speaker == pair.man:
            return "man"
    return USED_BEFORE.get(speaker or "")


def fits(speaker: str | None, voice: Voice) -> bool:
    """If a saved recap already has the voice that the reader wants. One from before is fine, so a
    better voice here never makes us speak every saved recap again."""
    return kind(speaker) in (None, voice)


async def speak(
    sarvam: Sarvam, text: str, language: str, mood: str, voice: Voice | None = None
) -> bytes:
    """The text as an MP3, in one go. For a recap, see speaking.py."""
    delivery = DELIVERIES.get(mood, NORMAL)
    return await sarvam.speak(
        text,
        language,
        model=MODEL,
        speaker=speaker(language, voice),
        pace=delivery.pace,
        expression=delivery.expression,
    )
