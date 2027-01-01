"""Comparing what someone types with titles and authors."""

import re
import unicodedata
from difflib import SequenceMatcher

# Accents on English letters. Indian vowel signs are other characters, and must stay
ACCENTS = re.compile("[\u0300-\u036f]")
# "Astronaut's" is "astronauts" for people who leave it out
APOSTROPHES = re.compile("['\u2018\u2019\u02bc`]")
ARTICLES = {"the", "a", "an"}
# Two words can be the same with a mistake, such as "astronomers" and "astronauts"
ALIKE = 0.65
# One wrong letter in four, such as "dine" and "dune". Not "centaurs" and "central"
NEARLY_THE_SAME = 0.75
# But then the other words must fit better. Alone, "aarachar" is not "sachar"
ALIKE_TOGETHER = 0.8


def plain_words(text: str) -> str:
    """Only what matters: small letters without accents, with one space between words."""
    letters = ACCENTS.sub("", unicodedata.normalize("NFKD", APOSTROPHES.sub("", text))).casefold()
    words = "".join(
        letter if unicodedata.category(letter)[0] in "LMN" else " " for letter in letters
    )
    return unicodedata.normalize("NFC", " ".join(words.split()))


def joined(text: str) -> str:
    """Without spaces, so "Prem Chand" is "premchand"."""
    return plain_words(text).replace(" ", "")


def without_article(words: str) -> str:
    first, _, rest = words.partition(" ")
    return rest if first in ARTICLES and rest else words


def likeness(typed: str, words: str, least: float = ALIKE) -> float:
    """How well the typed words fit, from 0 to 1. 0 if one of them is not there at all, so that
    "zzzz nothing" does not find every book with "nothing" in it. `least` is for a single word."""
    there = set(words.split())
    fits = [
        max((SequenceMatcher(None, word, other).ratio() for other in there), default=0)
        for word in typed.split()
    ]
    if not fits or min(fits) < least:
        return 0
    together = sum(fits) / len(fits)
    return together if together >= ALIKE_TOGETHER else 0
