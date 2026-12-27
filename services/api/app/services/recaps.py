"""Writing "Previously in your book", from what the reader said before."""

import re
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter
from pydantic_core import from_json

from app.clients.sarvam import Sarvam, unavailable
from app.repositories.tables import Entry
from app.schemas.text import on_one_line
from app.services.script import show
from app.services.takeaways import LANGUAGES
from app.services.takeaways import write as write_takeaways
from app.services.voices import letters_in

PROMPTS = Path(__file__).parent.parent / "prompts"


def read_instructions(parts: str) -> str:
    """The rules are the same for every recap. How it talks is kept apart, so we can add another
    style later.
    """
    instructions = (PROMPTS / "recap.md").read_text()
    for name, file in (("{parts}", parts), ("{style}", "recap_friend.md")):
        instructions = instructions.replace(name, (PROMPTS / file).read_text().strip())
    return instructions


INSTRUCTIONS = read_instructions("recap_parts_recent.md")
MAX_TOKENS = 1024
LONGEST_SECONDS = 30
# How many notes to use at first, and if that comes out too long
MOST_NOTES, FEWER_NOTES = 6, 4
SHORTER = "\nThe recap must be short. Use at most 12 words in each part."
NOT_I = (
    "\nYour last try had {wrong} in it. That is wrong. It was the reader who said these notes, so "
    'write the {spoken} for "you" there, and change the verb to match.'
)
PUNCTUATION = ".,?!।:;"
PARTS = TypeAdapter(dict[str, str])


@dataclass(frozen=True)
class Openings:
    """How each part starts. Asked to translate these itself, Sarvam often wrote the whole recap in
    English. None of them says if the reader is a man or a woman.
    """

    earlier: str
    last_time: str
    chapter: str
    question: str
    # Only for the whole book
    start: str
    then: str


OPENINGS = {
    "bn-IN": Openings(
        "আগে",
        "গতবার",
        "chapter {}-এ",
        "আর আপনার মনে একটা প্রশ্ন রয়ে গেল",
        "শুরুতে",
        "তারপর",
    ),
    "en-IN": Openings(
        "Earlier",
        "Last time",
        "in chapter {}",
        "And you were left with a question",
        "At first",
        "Then",
    ),
    "gu-IN": Openings(
        "પહેલાં",
        "ગયા વખતે",
        "chapter {} માં",
        "અને તમારા મનમાં એક સવાલ રહી ગયો",
        "શરૂઆતમાં",
        "પછી",
    ),
    "hi-IN": Openings(
        "पहले",
        "पिछली बार",
        "chapter {} में",
        "और आपके मन में एक सवाल रह गया",
        "शुरुआत में",
        "फिर",
    ),
    "kn-IN": Openings(
        "ಮೊದಲು",
        "ಕಳೆದ ಸಲ",
        "chapter {}ರಲ್ಲಿ",
        "ಮತ್ತೆ ನಿಮ್ಮ ಮನಸ್ಸಲ್ಲಿ ಒಂದು ಪ್ರಶ್ನೆ ಉಳೀತು",
        "ಮೊದಮೊದಲು",
        "ಆಮೇಲೆ",
    ),
    "ml-IN": Openings(
        "നേരത്തെ",
        "കഴിഞ്ഞ തവണ",
        "chapter {}-ൽ",
        "പിന്നെ നിങ്ങളുടെ മനസ്സിൽ ഒരു ചോദ്യം ബാക്കിയായി",
        "തുടക്കത്തിൽ",
        "പിന്നെ",
    ),
    "mr-IN": Openings(
        "आधी",
        "मागच्या वेळी",
        "chapter {} मध्ये",
        "आणि तुमच्या मनात एक प्रश्न राहिला",
        "सुरुवातीला",
        "नंतर",
    ),
    "od-IN": Openings(
        "ଆଗରୁ",
        "ଗତଥର",
        "chapter {}ରେ",
        "ଆଉ ଆପଣଙ୍କ ମନରେ ଗୋଟିଏ ପ୍ରଶ୍ନ ରହିଗଲା",
        "ଆରମ୍ଭରେ",
        "ତାପରେ",
    ),
    "pa-IN": Openings(
        "ਪਹਿਲਾਂ",
        "ਪਿਛਲੀ ਵਾਰ",
        "chapter {} ਵਿੱਚ",
        "ਅਤੇ ਤੁਹਾਡੇ ਮਨ ਵਿੱਚ ਇੱਕ ਸਵਾਲ ਰਹਿ ਗਿਆ",
        "ਸ਼ੁਰੂ ਵਿੱਚ",
        "ਫਿਰ",
    ),
    "ta-IN": Openings(
        "முன்னாடி",
        "போன தடவை",
        "chapter {}-ல",
        "உங்க மனசுல ஒரு கேள்வி இருந்தது",
        "ஆரம்பத்துல",
        "அப்புறம்",
    ),
    "te-IN": Openings(
        "ముందు",
        "పోయినసారి",
        "chapter {}లో",
        "మీ మనసులో ఒక ప్రశ్న మిగిలిపోయింది",
        "మొదట్లో",
        "తర్వాత",
    ),
}
# "I" and "my". The notes are full of them, but the recap says "you"
FIRST_PERSON = {
    "bn-IN": {"আমি", "আমার", "আমাকে"},
    "en-IN": {"I", "I'm", "my", "me", "My"},
    "gu-IN": {"હું", "મેં", "મને", "મારા", "મારી", "મારું", "મારો"},
    "hi-IN": {"मैं", "मैंने", "मुझे", "मुझको", "मेरा", "मेरी", "मेरे"},
    "kn-IN": {"ನಾನು", "ನನಗೆ", "ನನ್ನ", "ನನ್ನನ್ನು"},
    "ml-IN": {"ഞാൻ", "എനിക്ക്", "എന്റെ", "എന്നെ"},
    "mr-IN": {"मी", "मला", "माझा", "माझी", "माझे", "माझ्या"},
    "od-IN": {"ମୁଁ", "ମୋତେ", "ମୋର", "ମୋ"},
    "pa-IN": {"ਮੈਂ", "ਮੈਨੂੰ", "ਮੇਰਾ", "ਮੇਰੀ", "ਮੇਰੇ"},
    "ta-IN": {"நான்", "எனக்கு", "என்", "என்னை", "என்னோட"},
    "te-IN": {"నేను", "నాకు", "నా", "నన్ను"},
}
# How the recap should sound. Sarvam does not see the mood itself, or it says "you felt sad"
TONES: dict[str, str] = {
    "tense": "short, tight sentences",
    "sad": "gentle and slow",
    "happy": "light and warm",
    "romantic": "warm and tender",
    "funny": "light and playful",
    "calm": "gentle and quiet",
    "curious": "curious",
}


@dataclass(frozen=True)
class Notes:
    """What the reader said in one session."""

    # Oldest first
    said: list[str]
    # From the newest entry that has one
    chapter: str
    mood: str


@dataclass(frozen=True)
class Recap:
    # In the language's own script, because the voice needs that. Never sent to the app
    spoken: str
    # The same words, the way this reader likes to see them
    shown: str
    # How they felt last time. It changes how the voice sounds
    mood: str


def sessions(entries: Sequence[Entry], gap: timedelta) -> list[list[Entry]]:
    """Entries grouped by when the reader sat down to read. Newest first, like the entries."""
    grouped: list[list[Entry]] = []
    for entry in entries:
        if grouped and grouped[-1][-1].created_at - entry.created_at <= gap:
            grouped[-1].append(entry)
        else:
            grouped.append([entry])
    return grouped


async def write(
    sarvam: Sarvam, entries: Sequence[Entry], language: str, script: str | None, gap: timedelta
) -> Recap | None:
    """A recap of the book's entries, newest first. Nothing if none of them is about the book."""
    # Older sessions than these two had their own recap
    noted = [await notes_from(sarvam, session) for session in sessions(entries, gap)[:2]]
    noted = [notes for notes in noted if notes.said]
    if not noted:
        return None
    spoken = await _write(sarvam, noted, language)
    [shown] = await show(sarvam, [spoken], script)
    return Recap(spoken, shown, mood=noted[0].mood)


async def _write(sarvam: Sarvam, noted: list[Notes], language: str) -> str:
    """The words to speak, in their own script. The newest session's notes come first."""
    last, *before = noted
    spoken, opening = LANGUAGES[language], OPENINGS[language]
    said, question = open_question(last.said)
    earlier = before[0].said if before else []

    text = f"Write in {spoken}. Tone: {TONES.get(last.mood, 'plain and friendly')}.\n"
    if earlier:
        text += f"\nNotes for earlier:\n{lines(earlier)}\n"
    text += f"\nNotes from last time:\n{lines(said)}\n"
    if question:
        text += f"\nNote for question:\n{lines([question])}\n"
    text += '\nTalk to the reader as "you". Never say "I" or "my".'

    last_time = opening.last_time
    # Only a number fits these words in every language, not "Prologue" or "Pages 4-10"
    if last.chapter.isdecimal():
        last_time += f", {opening.chapter.format(last.chapter)}"
    openings = {"note_1": last_time}
    if earlier:
        openings["earlier"] = opening.earlier
    if question:
        openings["question"] = opening.question
    text += "\n\nOpening words:\n"
    text += "\n".join(f"{name}: {words}," for name, words in openings.items())

    async def ask(most_notes: int, *, short: bool = False, more: str = "") -> str | None:
        room = {"earlier": 1} if earlier else {}
        # If Sarvam has to choose, any note can land in any place
        notes = said if len(said) <= most_notes else [max(said, key=sentences)] * most_notes
        for number, note in enumerate(notes, 1):
            room[f"note_{number}"] = 1 if short else sentences(note)
        if question:
            room["question"] = sentences(question)
        written = await ask_for_parts(sarvam, INSTRUCTIONS, text + more, room, spoken)
        if written is None:
            return None
        return " ".join(
            after(openings[name], words) if name in openings else words
            for name, words in zip(room, written, strict=True)
        )

    return await best_of_two(
        language,
        letters_in(LONGEST_SECONDS, language, last.mood),
        lambda more: ask(MOST_NOTES, more=more),
        lambda: ask(FEWER_NOTES, short=True, more=SHORTER),
    )


async def best_of_two(
    language: str,
    longest: int,
    ask: Callable[[str], Awaitable[str | None]],
    ask_shorter: Callable[[], Awaitable[str | None]],
) -> str:
    """Ask once more if the first recap is broken, is too long, or says "I"."""

    def says_i(recap: str) -> set[str]:
        return FIRST_PERSON[language] & {word.strip(PUNCTUATION) for word in recap.split()}

    recap = await ask("")
    if recap is None or len(recap) > longest or says_i(recap):
        if recap and len(recap) > longest:
            again = await ask_shorter()
        elif recap:
            # Without naming the words, it makes the same mistake again
            wrong = ", ".join(sorted(says_i(recap)))
            again = await ask(NOT_I.format(wrong=wrong, spoken=LANGUAGES[language]))
        else:
            again = await ask("")
        both = filter(None, (recap, again))
        recap = min(both, key=lambda recap: (bool(says_i(recap)), len(recap)), default=None)
    if recap is None:
        raise unavailable()
    return recap


def after(opening: str, words: str) -> str:
    """Start with our opening words, once.

    Sarvam mostly writes them itself. Made to, it got stuck in Tamil and Telugu.
    """
    pieces = opening.split(", ")
    # It may leave out the chapter, so look for each piece
    for piece in pieces:
        words = words.removeprefix(piece).lstrip(" ,:")
    # Now and then it says the chapter again in the middle. Python does not count Indian vowel signs
    # as letters, so look for what comes after the word instead of where it ends
    if "chapter" in pieces[-1]:
        again = rf"(^|[\s,]+){re.escape(pieces[-1])},?(?=\s|[.?!।]|$)"
        words = on_one_line(re.sub(again, " ", words))
    # In English, a sentence that goes on has no capital letter
    if words.startswith(("You ", "Your ")):
        words = words[0].lower() + words[1:]
    return f"{opening}, {words}"


async def ask_for_parts(
    sarvam: Sarvam, instructions: str, text: str, room: dict[str, int], spoken: str
) -> list[str] | None:
    """The parts, with at most this many sentences in each. Nothing if one is missing."""
    answer = await sarvam.ask(
        "recap",
        instructions=instructions,
        text=text,
        answer_shape=_shape(room, spoken),
        max_tokens=MAX_TOKENS,
    )
    try:
        written = PARTS.validate_python(from_json(answer, allow_partial=True))
    except ValueError:
        return None
    if len(written) < len(room):
        return None
    return [on_one_line(words) for words in written.values()]


def open_question(said: list[str]) -> tuple[list[str], str | None]:
    """The last thing they asked, apart from the rest. Asked to find it, Sarvam made some up."""
    for place in range(len(said) - 1, -1, -1):
        rest = said[:place] + said[place + 1 :]
        if "?" in said[place] and rest:
            return rest, said[place]
    return said, None


def lines(notes: list[str]) -> str:
    return "\n".join(f"- {note}" for note in notes)


def _shape(room: dict[str, int], spoken: str) -> dict[str, Any]:
    """The shape Sarvam 105B must answer in.

    Its names say the language, so it keeps to it. With room for more sentences, it made things
    up to fill them.
    """
    # A quotation mark would end the text too early
    one = '[^".?!।\\\\]+[.?!।]'
    parts = {
        f"{name}_in_{spoken}": {"type": "string", "pattern": f"^({one}){{1,{most}}}$"}
        for name, most in room.items()
    }
    return {
        "type": "object",
        "properties": parts,
        "required": list(parts),
        "additionalProperties": False,
    }


def sentences(note: str) -> int:
    return min(max(len(re.findall(r"[.?!।]+(?:\s|$)", note)), 1), 3)


async def notes_from(sarvam: Sarvam, session: Sequence[Entry]) -> Notes:
    """What one session's entries say, oldest first."""
    said, chapter, mood = [], "", "neutral"
    for entry in reversed(session):
        takeaways, felt = entry.takeaways, entry.mood
        # If the reader removed them all, they stay out
        if not takeaways and not entry.edited_at:
            # Either Sarvam failed, or none of it was about the book. Trying again tells us which
            again = await write_takeaways(sarvam, entry.transcript, entry.language)
            takeaways, felt = again.takeaways, again.mood
        if takeaways:
            said += takeaways
            chapter, mood = entry.chapter or chapter, felt
    return Notes(said, chapter, mood)
