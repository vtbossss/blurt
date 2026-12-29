"""How far someone is in a book, but only when they say it: a page, a share, or the end.

We never work it out from the story here.
"""

import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

from app.clients.sarvam import Sarvam
from app.core.errors import ApiError
from app.schemas.books import MOST_PAGES

INSTRUCTIONS = (Path(__file__).parent.parent / "prompts" / "progress.md").read_text()
MAX_TOKENS = 60


def _any_of(*words: str) -> re.Pattern[str]:
    # The same letter can be typed as one character or as two
    return re.compile(unicodedata.normalize("NFC", "|".join(words)), re.IGNORECASE)


# Most entries have none of these words, and then there is nothing to ask or pay for. One too many
# only costs a question. For pages, for a share of the book, and for the end of it
SAYS_HOW_FAR = _any_of(
    *(r"\bpages?\b", r"\bpg\b", "pann[ae]", r"\bpaan", "paata", "pakka", r"\bpej", "prishth?"),
    *(r"\bhalf", "middle", "quarter", "third", "per ?cent", "%", "a+dh[aie]", "adhdhu", "ardh"),
    *("pa+th?i", "sagam", "paku?th?i"),
    *("finish", "complet", r"\bdone\b", "the end", "kh?atam", "khatm", "poor[aie]", "pur[aie]"),
    *("samapt", "sampl", "shesh", "mudi", "poorth?i", "mugi", "theer", "kazhinj"),
    *("पेज", "पन्न", "पृष्ठ", "पान", "आध", "अर्ध", "प्रतिशत", "टक्के", "तिहाई", "चौथाई"),
    *("खत्म", "ख़त्म", "खतम", "पूर", "समाप्त", "संप", "हाफ", "फिनिश"),
    *("পাতা", "পৃষ্ঠা", "পেজ", "অর্ধ", "আধ", "শতাংশ", "শেষ"),
    *("ਪੰਨ", "ਪੇਜ", "ਅੱਧ", "ਫ਼ੀਸਦੀ", "ਫੀਸਦੀ", "ਖ਼ਤਮ", "ਖਤਮ", "ਪੂਰ", "ਮੁੱਕ"),
    *("પાન", "પેજ", "પૃષ્ઠ", "અડધ", "અર્ધ", "ટકા", "પૂર", "ખતમ", "સમાપ્ત"),
    *("ପୃଷ୍ଠା", "ପେଜ", "ଅଧା", "ଅଧ", "ପ୍ରତିଶତ", "ଶେଷ", "ସରି"),
    *("பக்க", "பேஜ்", "பாதி", "சதவீத", "முடி"),
    *("పేజీ", "పుట", "సగ", "శాతం", "పూర్తి", "అయిపో", "ముగి"),
    *("ಪುಟ", "ಪೇಜ್", "ಅರ್ಧ", "ಶೇಕಡಾ", "ಮುಗಿ", "ಪೂರ್ತಿ"),
    *("പേജ", "താള", "പകുതി", "ശതമാന", "തീർ", "തീര്", "കഴിഞ്ഞ", "മുഴുവ"),
)

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class HowFar:
    page: int | None = None
    # Of their own copy
    pages: int | None = None
    percent: int | None = None


NOTHING = HowFar()


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int | None
    pages: int | None
    percent: int | None


async def find(sarvam: Sarvam, words: str) -> HowFar:
    """What they said, or nothing. It never fails, because their words matter more."""
    if not SAYS_HOW_FAR.search(unicodedata.normalize("NFC", words)):
        return NOTHING
    try:
        answer = await sarvam.ask(
            "progress",
            instructions=INSTRUCTIONS,
            text=f"What they said:\n\n{words}",
            answer_shape=Answer.model_json_schema(),
            max_tokens=MAX_TOKENS,
        )
        said = Answer.model_validate_json(answer)
    except (ApiError, ValidationError):
        logger.warning("An entry gets no progress, because Sarvam did not find it")
        return NOTHING
    page = said.page if said.page and 0 < said.page <= MOST_PAGES else None
    pages = said.pages if said.pages and 0 < said.pages <= MOST_PAGES else None
    if page and pages and page > pages:
        # One of the two is wrong, and we cannot know which
        page = pages = None
    percent = said.percent if said.percent and 0 < said.percent <= 100 else None
    return HowFar(page, pages, percent)
