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
    "hi-IN": Pair(woman="roopa_hi_companion", man="shubh_hi_stories_mixed"),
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


# How many letters the slower of the two voices says in a second, measured on Dec 27, 2026. After
# changing a voice, measure it again: letters divided by the length of a clip
LETTERS_PER_SECOND = {
    "bn-IN": 12.3,
    "en-IN": 14.0,
    "gu-IN": 12.5,
    "hi-IN": 16.0,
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
    # Higher sounds livelier, but too high can sound odd. 0.6 is Sarvam's own choice
    expression: float


NORMAL = Delivery(pace=1, expression=0.6)
GENTLE = Delivery(pace=0.93, expression=0.6)
LIVELY = Delivery(pace=1.05, expression=0.75)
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
    return int(seconds * LETTERS_PER_SECOND[language] * min(pace, 1))


def speaker(language: str, voice: Voice | None = None) -> str:
    """A woman's voice, unless the reader chose a man's."""
    pair = VOICES[language]
    return pair.man if voice == "man" else pair.woman


async def speak(
    sarvam: Sarvam, text: str, language: str, mood: str, voice: Voice | None = None
) -> bytes:
    """The text as an MP3."""
    delivery = DELIVERIES.get(mood, NORMAL)
    return await sarvam.speak(
        text,
        language,
        model=MODEL,
        speaker=speaker(language, voice),
        pace=delivery.pace,
        expression=delivery.expression,
    )
