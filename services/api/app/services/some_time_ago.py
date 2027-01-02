"""Telling an old session. "I want to try it tomorrow" was right on that day, but not when the
reader hears it weeks later.

In the other languages, Sarvam writes every sentence, so the rule for it is enough. In English and
Hindi we often use the reader's own words, and then we have to find these ourselves.
"""

import re

from app.services.first_person import ABOUT_THE_READER

RULE = (
    "\nThe reader said these notes some time ago. Tell what they did, thought, felt, wanted or "
    'planned in the past: "you wanted", and not "you want". Words about that day change too: '
    '"today" is "that day", and "tomorrow" is "the next day". Leave out "now". What a book teaches '
    "can stay as it is.\n"
)
# Short Hindi notes came back with "है", until we said this too
RULES = {"hi-IN": RULE + 'In Hindi, such a sentence ends with "था", "थी" or "थे", never with "है".\n'}
# Hindi notes are full of English words, so these count there too
DAYS = (
    r"\b(?:today|tonight|tomorrow|yesterday|now(?! and then)|"
    r"(?:this|next|last) (?:morning|afternoon|evening|night|week|weekend|month|year))\b"
)
THAT_DAY = {
    "en-IN": re.compile(DAYS, re.IGNORECASE),
    "hi-IN": re.compile(
        rf"(?:^|(?<=\s))(?:अब|अभी|आज|कल|परसों)(?=[\s,.?!।]|$)|{DAYS}", re.IGNORECASE
    ),
}
# What the reader thought or wanted then. They may have changed their mind since
STILL_TRUE = {
    "en-IN": re.compile(
        r"\bI(?:['\u2019](?:m|ll)|(?: \w+ly| still| also| never| always| just)*"
        r" (?:am|do|don['\u2019]t|will|won['\u2019]t|can|can['\u2019]t|cannot|want|need|have to|"
        r"plan|hope|wish|think|believe|guess|bet|know|wonder|feel|like|love|hate|trust|understand|"
        r"agree))\b"
    ),
    "hi-IN": re.compile(r"(?:^|\s)(?:है|हैं)(?=[\s,.?!।]|$)"),
}
# Only where one word is enough. "कल" is both yesterday and tomorrow, and "now" can mean too much
IN_OTHER_WORDS = {
    "en-IN": {
        "today": "that day",
        "tonight": "that night",
        "tomorrow": "the next day",
        "yesterday": "the day before",
    },
    "hi-IN": {"आज": "उस दिन", "अब": "तब", "अभी": "तब"},
}


def rule(language: str) -> str:
    """What Sarvam has to know about the notes of an old session."""
    return RULES.get(language, RULE)


def fits_only_that_day(note: str, language: str) -> bool:
    """If the reader's own words would sound wrong today."""
    if language not in THAT_DAY:
        return False
    about_them = ABOUT_THE_READER[language].search(note) and STILL_TRUE[language].search(note)
    return bool(THAT_DAY[language].search(note) or about_them)


def as_seen_today(words: str, language: str) -> str:
    """The last way out, for what Sarvam left as it was."""
    others = IN_OTHER_WORDS.get(language)
    if not others:
        return words

    def change(word: re.Match[str]) -> str:
        said = word[0]
        told = others.get(said.lower(), said)
        return told[0].upper() + told[1:] if said[0].isupper() else told

    return THAT_DAY[language].sub(change, words)
