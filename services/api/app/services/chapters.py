"""The chapter someone is in, but only when they say it themselves.

The app never asks. We tried to work it out from the story too, and Sarvam was often far off.
"""

import logging
import re
import unicodedata
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "chapter.md").read_text()
MAX_TOKENS = 30
# More than any book has. A bigger number is a page, or a mistake
MOST_CHAPTERS = 200


def _any_of(*words: str) -> re.Pattern[str]:
    # The same letter can be typed as one character or as two
    return re.compile(unicodedata.normalize("NFC", "|".join(words)), re.IGNORECASE)


# Most people never say it, and then there is nothing to ask or pay for. In English letters, and in
# the scripts of our languages, as the English word and as their own
SAYS_CHAPTER = _any_of(
    "chapter",
    r"\bch\.? ?\d",
    "chaptar",
    "adh?h?ya+y",
    "a(th?)+iya+y",
    "prakaran",
    *("अध्याय", "चैप्टर", "चॅप्टर", "प्रकरण"),
    *("অধ্যায়", "চ্যাপ্টার"),
    *("ਅਧਿਆਇ", "ਚੈਪਟਰ"),
    *("અધ્યાય", "પ્રકરણ", "ચેપ્ટર"),
    *("ଅଧ୍ୟାୟ", "ଚାପ୍ଟର"),
    *("அத்தியாய", "அத்யாய", "சாப்டர்", "சேப்டர்"),
    *("అధ్యాయ", "చాప్టర్"),
    *("ಅಧ್ಯಾಯ", "ಚಾಪ್ಟರ್"),
    *("അധ്യായ", "അദ്ധ്യായ", "ചാപ്റ്റ"),
)

logger = logging.getLogger(__name__)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chapter: int | None


async def find(sarvam: Sarvam, words: str) -> str:
    """The number, or nothing. It never fails, because their words matter more."""
    if not SAYS_CHAPTER.search(unicodedata.normalize("NFC", words)):
        return ""
    try:
        answer = await sarvam.ask(
            "chapter",
            instructions=INSTRUCTIONS,
            text=f"What they said:\n\n{words}",
            answer_shape=Answer.model_json_schema(),
            max_tokens=MAX_TOKENS,
        )
        chapter = Answer.model_validate_json(answer).chapter
    except (ApiError, ValidationError):
        logger.warning("An entry gets no chapter, because Sarvam did not find it")
        return ""
    return str(chapter) if chapter and 0 < chapter <= MOST_CHAPTERS else ""
