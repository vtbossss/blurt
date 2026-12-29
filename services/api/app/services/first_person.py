"""Turning "I" into "you". The notes are full of "I" and "my", but a recap talks to the reader.

And the other way around: "he" in a note must never become "you".
"""

import re

PUNCTUATION = ".,?!।:;"
WORD = re.compile(rf'[^\s"“”{PUNCTUATION}]+')
SENTENCE = re.compile(r"[^.?!।]+")

# Safe to change by ourselves, because nothing else in the sentence has to change with them. Sarvam
# often copies them from the notes. Asked to fix them, it did it again, or broke the sentence
SAME_SENTENCE = {
    "bn-IN": {
        "আমার": "আপনার",
        "আমারও": "আপনারও",
        "আমাকে": "আপনাকে",
        "আমাকেও": "আপনাকেও",
    },
    "en-IN": {"my": "your", "My": "Your", "me": "you", "myself": "yourself"},
    "gu-IN": {
        "મને": "તમને",
        "મેં": "તમે",
        "મારા": "તમારા",
        "મારી": "તમારી",
        "મારું": "તમારું",
        "મારો": "તમારો",
    },
    "hi-IN": {
        "मुझे": "आपको",
        "मुझको": "आपको",
        "मैंने": "आपने",
        "मेरा": "आपका",
        "मेरी": "आपकी",
        "मेरे": "आपके",
    },
    "kn-IN": {
        "ನನಗೆ": "ನಿಮಗೆ",
        "ನನಗೂ": "ನಿಮಗೂ",
        "ನಂಗೆ": "ನಿಮಗೆ",
        "ನನ್ನ": "ನಿಮ್ಮ",
        "ನನ್ನನ್ನು": "ನಿಮ್ಮನ್ನು",
    },
    # Verbs do not change with the person in Malayalam, so "I" itself is safe too
    "ml-IN": {
        "ഞാൻ": "നിങ്ങൾ",
        "ഞാനും": "നിങ്ങളും",
        "എനിക്ക്": "നിങ്ങൾക്ക്",
        "എനിക്കു": "നിങ്ങൾക്കു",
        "എനിക്കും": "നിങ്ങൾക്കും",
        "എന്റെ": "നിങ്ങളുടെ",
        "എന്നെ": "നിങ്ങളെ",
    },
    "mr-IN": {
        "मला": "तुम्हाला",
        "मलाही": "तुम्हालाही",
        "माझा": "तुमचा",
        "माझी": "तुमची",
        "माझे": "तुमचे",
        "माझं": "तुमचं",
        "माझ्या": "तुमच्या",
    },
    "od-IN": {"ମୋତେ": "ଆପଣଙ୍କୁ", "ମୋର": "ଆପଣଙ୍କର", "ମୋ": "ଆପଣଙ୍କ"},
    "pa-IN": {
        "ਮੈਨੂੰ": "ਤੁਹਾਨੂੰ",
        "ਮੇਰਾ": "ਤੁਹਾਡਾ",
        "ਮੇਰੀ": "ਤੁਹਾਡੀ",
        "ਮੇਰੇ": "ਤੁਹਾਡੇ",
    },
    "ta-IN": {
        "எனக்கு": "உங்களுக்கு",
        "எனக்கும்": "உங்களுக்கும்",
        "என்": "உங்கள்",
        "என்னை": "உங்களை",
        "என்னோட": "உங்களோட",
    },
    "te-IN": {
        "నాకు": "మీకు",
        "నాకూ": "మీకూ",
        "నా": "మీ",
        "నన్ను": "మిమ్మల్ని",
    },
}
# Verbs that say "I" by themselves, such as "I thought" in one word
VERBS = {
    "bn-IN": {"ভেবেছিলাম": "ভেবেছিলেন", "ভাবলাম": "ভাবলেন"},
    "kn-IN": {"ಅಂದುಕೊಂಡೆ": "ಅಂದುಕೊಂಡಿರಿ", "ಅಂದ್ಕೊಂಡೆ": "ಅಂದ್ಕೊಂಡ್ರಿ"},
    "od-IN": {"ଭାବିଥିଲି": "ଭାବିଥିଲେ", "ଭାବିଲି": "ଭାବିଲେ"},
    "ta-IN": {"நினைத்தேன்": "நினைத்தீர்கள்", "நினைச்சேன்": "நினைச்சீங்க"},
    "te-IN": {"అనుకున్నాను": "అనుకున్నారు"},
}
# "I" itself, only next to one of those verbs. Then the whole sentence is right
WITH_THOSE_VERBS = {
    "bn-IN": {"আমি": "আপনি"},
    "kn-IN": {"ನಾನು": "ನೀವು"},
    "od-IN": {"ମୁଁ": "ଆପଣ"},
    "ta-IN": {"நான்": "நீங்கள்"},
    "te-IN": {"నేను": "మీరు"},
}
# The rest of the sentence changes with these, so only Sarvam can fix them. In Hindi, "मैं रोया"
# becomes "आप रोए"
NEEDS_SARVAM = {
    "bn-IN": {"আমি", "আমিও"},
    "en-IN": {"I", "I'm", "I've", "I\u2019m", "I\u2019ve"},
    "gu-IN": {"હું"},
    "hi-IN": {"मैं"},
    "kn-IN": {"ನಾನು", "ನಾನೂ"},
    "ml-IN": set(),
    "mr-IN": {"मी", "मीही"},
    "od-IN": {"ମୁଁ"},
    "pa-IN": {"ਮੈਂ"},
    "ta-IN": {"நான்", "நானும்"},
    "te-IN": {"నేను", "నేనూ"},
}


def to_you(text: str, language: str) -> str:
    """The words we can safely change ourselves."""
    verbs = VERBS.get(language, {})

    def change(sentence: re.Match[str]) -> str:
        words = SAME_SENTENCE[language] | verbs
        if verbs.keys() & set(WORD.findall(sentence[0])):
            words = words | WITH_THOSE_VERBS[language]
        return WORD.sub(lambda word: words.get(word[0], word[0]), sentence[0])

    return SENTENCE.sub(change, text)


def still_says_i(text: str, language: str) -> set[str]:
    """What is left for Sarvam to fix."""
    return NEEDS_SARVAM[language] & set(WORD.findall(text))


# English verbs hardly change with the person, so here the rest of the sentence is easy too
OFTEN = "(still |also |really |never |always |just |only |now )?"
I_IN_ENGLISH = (
    (rf"\bI {OFTEN}am\b", r"you \1are"),
    (rf"\bI {OFTEN}was\b", r"you \1were"),
    (r"\bI wasn(['\u2019])t\b", r"you weren\1t"),
    (r"\b([Ww])as I\b", r"\1ere you"),
    (r"\b([Aa])m I\b", r"\1re you"),
    (r"\bI(['\u2019])m\b", r"you\1re"),
    (r"\bI(?=['\u2019](?:ve|ll|d)\b)", "you"),
    # Not "World War I." or "Elizabeth I,"
    (r"\bI(?= [a-z])", "you"),
)


def without_i(text: str, language: str) -> str:
    """The last way out, if Sarvam was asked twice and still said "I"."""
    if language != "en-IN" or not still_says_i(text, language):
        return text
    for said, told in I_IN_ENGLISH:
        text = re.sub(said, told, text)
    return re.sub(r"(^|[.?!]\s+)you\b", r"\1You", text)


# Any word that says that the note is about the reader too
ABOUT_THE_READER = {
    "en-IN": re.compile(
        r"\b(?:I|I['\u2019]\w+|me|my|mine|myself|we|us|our|ours|ourselves)\b", re.IGNORECASE
    ),
    # Also "I am" and "I will", such as "सोता हूँ" and "पढ़ूँगा"
    "hi-IN": re.compile(
        r"(?:^|\s)(?:मैं|मैंने|मुझ\S*|मेर\S*|हम\S*|अपन\S*|\S*(?:ूँ|ूं|ऊँ|ऊं|ूँगा|ूँगी|ूंगा|ूंगी))(?=[\s,.?!।]|$)"
    ),
}
TALKS_TO_THE_READER = {
    "en-IN": re.compile(r"\b(?:you|your|yours|yourself)\b", re.IGNORECASE),
    "hi-IN": re.compile(r"(?:^|\s)(?:आप|आपने|आपको|आपका|आपकी|आपके|आपसे|आपमें)(?=[\s,.?!।]|$)"),
}
# The one thing we ask it to add
YOU_READ = {
    "en-IN": re.compile(r"\byou read (?:that|about)\b", re.IGNORECASE),
    "hi-IN": re.compile(r"आपने पढ़ा(?: था)? कि"),
}


# In the other languages, "I" can be a part of the verb, and then we cannot tell. But "my" is always
# a word. How it can start, and then "your"
MY_AND_YOUR = {
    "bn-IN": (("আমা", "আমি", "নিজে"), {"আপনার", "আপনারও"}),
    "gu-IN": (("માર", "અમાર", "મને", "મેં", "હું", "પોતાન"), {"તમારા", "તમારી", "તમારું", "તમારો"}),
    "kn-IN": (("ನನ್ನ", "ನಮ್ಮ", "ನನಗ", "ನಂಗ", "ನಾನ"), {"ನಿಮ್ಮ"}),
    "ml-IN": (("എന്റെ", "എനിക്ക", "എന്നെ", "ഞാ", "ഞങ്ങ", "നമ്മ"), {"നിങ്ങളുടെ"}),
    "mr-IN": (
        ("माझ", "मला", "मी", "आमच", "आपल"),
        {"तुमचा", "तुमची", "तुमचे", "तुमचं", "तुमच्या"},
    ),
    "od-IN": (("ମୋ", "ମୁଁ", "ଆମ", "ନିଜ"), {"ଆପଣଙ୍କ", "ଆପଣଙ୍କର"}),
    "pa-IN": (("ਮੇਰ", "ਮੈਂ", "ਮੈਨੂੰ", "ਸਾਡ", "ਆਪਣ"), {"ਤੁਹਾਡਾ", "ਤੁਹਾਡੀ", "ਤੁਹਾਡੇ"}),
    "ta-IN": (("என", "எங்க", "நான", "நம்ம"), {"உங்கள்", "உங்க", "உங்களுடைய", "உங்களோட"}),
    "te-IN": (("నా", "నే", "నన్న", "మా", "మన"), {"మీ"}),
}


def puts_the_reader_in(note: str, told: str, language: str) -> bool:
    """If the note is only about others, but its sentence in the recap says "you".

    "He wrote to his father" once became "you wrote to your father", and Gandhi's honesty became
    "your honesty". In English and Hindi we see every "you", and in the others only "your".
    """
    if language in MY_AND_YOUR:
        my, your = MY_AND_YOUR[language]
        about_me = any(word.startswith(my) for word in WORD.findall(note))
        return not about_me and bool(your & set(WORD.findall(told)))
    if ABOUT_THE_READER[language].search(note):
        return False
    return bool(TALKS_TO_THE_READER[language].search(YOU_READ[language].sub("", told)))


# A second verb about "I", as in "I cried and was angry". Then "you" is not the only change
ANOTHER_VERB = re.compile(
    r"(?:\b(?:and|but|or|then|so)|,)\s+(?:\w+\s+)?(?:was|am|wasn['\u2019]t)\b"
)
QUOTES = re.compile(r'["\u201c\u201d]')
HINDI = re.compile(r"[\u0900-\u097f]")


def told_to_you(note: str, language: str) -> str | None:
    """The reader's own note, said to them. Nothing if we are not sure that "I" to "you" is all that
    has to change. Only for the languages where we know every word that means the reader.

    It is always true. Sarvam sometimes told the next note in its place.
    """
    if language not in ABOUT_THE_READER or QUOTES.search(note):
        # In a quote, "I" is someone in the book
        return None
    if language == "hi-IN" and not HINDI.search(note):
        return None
    if language == "en-IN" and still_says_i(note, language) and ANOTHER_VERB.search(note):
        return None
    told = without_i(to_you(note, language), language).strip()
    if not told or ABOUT_THE_READER[language].search(told):
        return None
    # Someone who corrects a note can leave out the full stop, and the voice needs it
    return told if told[-1] in ".?!।" else told + ("।" if language == "hi-IN" else ".")
