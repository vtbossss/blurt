"""Writing "Previously in your book", from what the reader said before."""

import re
from collections.abc import Awaitable, Callable, Container, Sequence
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any

from pydantic import TypeAdapter
from pydantic_core import from_json

from app.clients.sarvam import Sarvam, unavailable
from app.repositories.tables import Entry
from app.schemas.text import on_one_line
from app.services.first_person import (
    ABOUT_THE_READER,
    WORD,
    puts_the_reader_in,
    still_says_i,
    to_you,
    told_to_you,
    without_i,
)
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
MOST_NOTES = 6
# How much of their full words to send, so a long session does not cost more and more
MOST_WORDS = 3000
# A few seconds more do no harm, and are cheaper than writing it again
A_LITTLE_OVER = 1.1
# A dot after these does not end a sentence
SHORT_FORM = re.compile(r"(?:^|\s)(?:Dr|Mr|Mrs|Ms|St|[A-Z]|डॉ)\.$")
# These start with a small letter after "Last time,". A name does not
NO_CAPITAL = (
    *("You ", "Your ", "The ", "A ", "An ", "It ", "He ", "She ", "They ", "His ", "Her "),
    *("Their ", "There ", "This ", "These ", "In ", "At ", "Everyone ", "Nobody ", "Someone "),
    *("Something ", "Nothing ", "If ", "When ", "Maybe ", "Don't "),
)
# "I wonder if she comes back" can well become a question
WONDERS = re.compile(r"\b(?:if|whether|wonder\w*|why|what|how|who|when|where)\b", re.IGNORECASE)
# A letter of any Indian script
OWN_SCRIPT = re.compile(r"[\u0900-\u0963\u0966-\u0d7f]")
# How much of a note must be in the recap, or it is lost
HALF = 0.5
# Two sentences with this much in common say the same
MOSTLY = 0.7
# With less of the note than this, a sentence tells something else
A_LITTLE = 0.25
SHORTER = "\nThe recap must be short. Use at most 12 words in each sentence."
NOT_I = (
    "\nYour last try had {wrong} in it. That is wrong. It was the reader who said these notes, so "
    'write the {spoken} for "you" there, and change the verb to match. What someone else did stays '
    'theirs: "he" is still "he".'
)
ONE_LANGUAGE = (
    "\nYour last try had a sentence in another language. That is wrong. Write every sentence in "
    "{spoken}, also when its note is in another language."
)
PARTS = TypeAdapter(dict[str, str])


@dataclass(frozen=True)
class Openings:
    """How each part starts. Asked to translate these itself, Sarvam often wrote the whole recap in
    English. None of them says if the reader is a man or a woman.
    """

    last_time: str
    chapter: str
    question: str
    # Only for the whole book. Two for what comes next, or a long journey says "then" each time
    start: str
    then: str
    after_that: str
    # Only for one session from before. "Last time" would be wrong there
    that_time: str


OPENINGS = {
    "bn-IN": Openings(
        "গতবার",
        "chapter {}-এ",
        "আর আপনার মনে একটা প্রশ্ন রয়ে গেল",
        "শুরুতে",
        "তারপর",
        "এরপর",
        "সেবার",
    ),
    "en-IN": Openings(
        "Last time",
        "in chapter {}",
        "And you were left with a question",
        "At first",
        "Then",
        "After that",
        "That time",
    ),
    "gu-IN": Openings(
        "ગયા વખતે",
        "chapter {} માં",
        "અને તમારા મનમાં એક સવાલ રહી ગયો",
        "શરૂઆતમાં",
        "પછી",
        "એ પછી",
        "તે વખતે",
    ),
    "hi-IN": Openings(
        "पिछली बार",
        "chapter {} में",
        "और आपके मन में एक सवाल रह गया",
        "शुरुआत में",
        "फिर",
        "उसके बाद",
        "उस बार",
    ),
    "kn-IN": Openings(
        "ಕಳೆದ ಸಲ",
        "chapter {}ರಲ್ಲಿ",
        "ಮತ್ತೆ ನಿಮ್ಮ ಮನಸ್ಸಲ್ಲಿ ಒಂದು ಪ್ರಶ್ನೆ ಉಳೀತು",
        "ಮೊದಮೊದಲು",
        "ಆಮೇಲೆ",
        "ಅದಾದ ಮೇಲೆ",
        "ಆ ಸಲ",
    ),
    "ml-IN": Openings(
        "കഴിഞ്ഞ തവണ",
        "chapter {}-ൽ",
        "പിന്നെ നിങ്ങളുടെ മനസ്സിൽ ഒരു ചോദ്യം ബാക്കിയായി",
        "തുടക്കത്തിൽ",
        "പിന്നെ",
        "അതിനു ശേഷം",
        "ആ തവണ",
    ),
    "mr-IN": Openings(
        "मागच्या वेळी",
        "chapter {} मध्ये",
        "आणि तुमच्या मनात एक प्रश्न राहिला",
        "सुरुवातीला",
        "नंतर",
        "त्यानंतर",
        "त्या वेळी",
    ),
    "od-IN": Openings(
        "ଗତଥର",
        "chapter {}ରେ",
        "ଆଉ ଆପଣଙ୍କ ମନରେ ଗୋଟିଏ ପ୍ରଶ୍ନ ରହିଗଲା",
        "ଆରମ୍ଭରେ",
        "ତାପରେ",
        "ଏହା ପରେ",
        "ସେଥର",
    ),
    "pa-IN": Openings(
        "ਪਿਛਲੀ ਵਾਰ",
        "chapter {} ਵਿੱਚ",
        "ਅਤੇ ਤੁਹਾਡੇ ਮਨ ਵਿੱਚ ਇੱਕ ਸਵਾਲ ਰਹਿ ਗਿਆ",
        "ਸ਼ੁਰੂ ਵਿੱਚ",
        "ਫਿਰ",
        "ਉਸ ਤੋਂ ਬਾਅਦ",
        "ਉਸ ਵਾਰ",
    ),
    "ta-IN": Openings(
        "போன தடவை",
        "chapter {}-ல",
        "உங்க மனசுல ஒரு கேள்வி இருந்தது",
        "ஆரம்பத்துல",
        "அப்புறம்",
        "அதுக்கு அப்புறம்",
        "அந்த தடவை",
    ),
    "te-IN": Openings(
        "పోయినసారి",
        "chapter {}లో",
        "మీ మనసులో ఒక ప్రశ్న మిగిలిపోయింది",
        "మొదట్లో",
        "తర్వాత",
        "ఆ తర్వాత",
        "ఆసారి",
    ),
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
    # Empty if they talked about more than one
    chapter: str
    mood: str
    # Everything they said, so we know who "he" is
    words: str = ""


@dataclass(frozen=True)
class Recap:
    # In the language's own script, because the voice needs that. Never sent to the app
    spoken: str
    # The same words, the way this reader likes to see them
    shown: str
    # How they felt last time. It changes how the voice sounds
    mood: str


def sessions(entries: Sequence[Entry], gap: timedelta) -> list[list[Entry]]:
    """Entries grouped by when the reader sat down to read. Newest first, like the entries.

    A new one begins after a long gap, or because they asked for a new journal.
    """
    grouped: list[list[Entry]] = []
    for entry in entries:
        later = grouped[-1][-1] if grouped else None
        if later and not later.new_session and later.created_at - entry.created_at <= gap:
            grouped[-1].append(entry)
        else:
            grouped.append([entry])
    return grouped


async def write(
    sarvam: Sarvam, entries: Sequence[Entry], language: str, script: str | None, gap: timedelta
) -> Recap | None:
    """A recap of the last session, from the entries of a book, newest first. Nothing if there is
    nothing about the book.
    """
    # If they only talked about other things last time, the session before that is the last one
    for session in sessions(entries, gap)[:2]:
        last = await notes_from(sarvam, session)
        if last.said:
            spoken = await _write(sarvam, last, language)
            [shown] = await show(sarvam, [spoken], script)
            return Recap(spoken, shown, mood=last.mood)
    return None


async def _write(sarvam: Sarvam, last: Notes, language: str) -> str:
    """The words to speak, in their own script."""
    spoken, opening = LANGUAGES[language], OPENINGS[language]
    said, question = open_question(last.said)

    last_time = opening.last_time
    # Only a number fits these words in every language, not "Prologue" or "Pages 4-10"
    if last.chapter.isdecimal():
        last_time += f", {opening.chapter.format(last.chapter)}"
    openings = {"note_1": last_time}
    if question:
        openings["question"] = opening.question

    longest = letters_in(LONGEST_SECONDS, language, last.mood)
    taken = sum(len(words) for words in openings.values()) + len(question or "")

    async def ask(letters: int, more: str) -> str | None:
        notes = newest_that_fit(said, letters)
        # One part for each sentence. With room for more in one part, Sarvam joined some, and
        # made up others to fill it, or lost the last ones
        told = [sentence for note in notes for sentence in split(note)]
        text = f"Write in {spoken}. Tone: {TONES.get(last.mood, 'plain and friendly')}.\n"
        text += f"\nNotes from last time:\n{lines(in_one_language(told, language))}\n"
        if question:
            text += f"\nNote for question:\n{lines(in_one_language([question], language))}\n"
        # Without them, "he stole it" once became "you stole it"
        if left_out := said[: len(said) - len(notes)][-MOST_NOTES:]:
            text += f"\nSaid just before that, so you know who is who:\n{lines(left_out)}\n"
        # We keep only what mattered most, so the note with the name may be gone. Then "he wrote it
        # to his father" became "you wrote it to your father"
        if last.words:
            text += f"\nEverything they said, so you know who is who:\n{last.words}\n"
        text += '\nTalk to the reader as "you". Never say "I" or "my".'
        text += "\n\nOpening words:\n"
        text += "\n".join(f"{name}: {words}," for name, words in openings.items())

        room = {f"note_{number}": 1 for number in range(1, len(told) + 1)}
        if question:
            room["question"] = sentences(question)
        others = {
            f"note_{number}"
            for number, note in enumerate(told, 1)
            if mixes_languages(note, language)
        }
        if question and mixes_languages(question, language):
            others.add("question")
        # What we can say ourselves. But let Sarvam start, because "last time, you didn't trust him"
        # is better than "last time, you don't trust him"
        ours = {f"note_{number}": note for number, note in enumerate(told, 1) if number > 1}
        if question:
            ours["question"] = question
        own = {
            name: words
            for name, note in ours.items()
            if name not in others and (words := said_to_you(note, language))
        }
        written = await ask_for_parts(
            sarvam, INSTRUCTIONS, text + more, room, spoken, others, can_miss=own
        )
        if written is None:
            return None
        parts = dict(zip(room, written, strict=True))
        for name, words in own.items():
            # Sarvam mixed up short notes, so where we are sure, their own words are better
            if not parts[name] or told_to_you(ours[name], language):
                parts[name] = words
        names = [f"note_{number}" for number in range(1, len(told) + 1)]
        mended = tell_each_once(
            told,
            [parts[name] for name in names],
            language,
            {place for place, name in enumerate(names) if name in others},
        )
        parts |= zip(names, mended, strict=True)
        for name, note in zip(names, told, strict=True):
            # Never the only sentence, because then there would be no recap
            if name != "note_1" and name in others and asks_something_new(note, parts[name]):
                del parts[name]
        return " ".join(
            after(openings[name], words) if name in openings else once(opening.last_time, words)
            for name, words in parts.items()
        )

    return await best_of_two(
        language,
        longest,
        lambda more: ask(longest - taken, more),
        lambda more: ask(longest * 2 // 3 - taken, SHORTER + more),
    )


def newest_that_fit(notes: list[str], letters: int) -> list[str]:
    """What they said last, as whole thoughts. Asked to choose, Sarvam took the first ones, and left
    out how it ended. A recap is about as long as its notes.
    """
    kept: list[str] = []
    for note in reversed(notes[-MOST_NOTES:]):
        letters -= len(note)
        if kept and letters < 0:
            break
        kept.append(note)
    return kept[::-1]


async def best_of_two(
    language: str,
    longest: int,
    ask: Callable[[str], Awaitable[str | None]],
    ask_shorter: Callable[[str], Awaitable[str | None]],
) -> str:
    """Ask once more if the first recap is broken, is too long, says "I", repeats itself, or mixes
    whole sentences of two languages.
    """

    def problems(recap: str) -> tuple[bool, bool, bool]:
        """The worst one first."""
        says_i = bool(still_says_i(recap, language))
        return mixes_languages(recap, language), says_i, repeats(recap, language)

    recap = _to_you(await ask(""), language)
    wrong = still_says_i(recap or "", language)
    too_long = recap is not None and len(recap) > longest * A_LITTLE_OVER
    if recap is None or too_long or any(problems(recap)):
        # Without naming the words, it makes the same mistake again
        named = ", ".join(sorted(wrong))
        more = NOT_I.format(wrong=named, spoken=LANGUAGES[language]) if wrong else ""
        if recap and mixes_languages(recap, language):
            more += ONE_LANGUAGE.format(spoken=LANGUAGES[language])
        again = _to_you(await (ask_shorter if too_long else ask)(more), language)
        both = filter(None, (recap, again))
        recap = min(both, key=lambda recap: (*problems(recap), len(recap)), default=None)
    if recap is None:
        raise unavailable()
    return without_i(recap, language)


def in_one_language(notes: list[str], language: str) -> list[str]:
    """Say it right at the note. Told only once for all of them, Sarvam left some as they were."""
    return [
        f"{note} (say this in {LANGUAGES[language]})" if mixes_languages(note, language) else note
        for note in notes
    ]


def mixes_languages(recap: str, language: str) -> bool:
    """After notes in Hindi and then in English, Sarvam sometimes left some of them as they were.

    English words inside a sentence are fine, because people talk like that.
    """
    if language == "en-IN":
        return bool(OWN_SCRIPT.search(recap))
    return any(
        len(sentence.split()) > 3 and not OWN_SCRIPT.search(sentence) for sentence in split(recap)
    )


def asks_something_new(note: str, told: str) -> bool:
    """If an English note asks nothing, but its sentence in another language does.

    Made to change the language, Sarvam once asked if the next chapter would say more.
    """
    return "?" in told and "?" not in note and not WONDERS.search(note)


def repeats(recap: str, language: str) -> bool:
    """Now and then Sarvam puts everything in the first parts, and then says it again."""
    told = split(recap)
    nearly_the_same = any(
        min(len(one.split()), len(other.split())) > 5
        and min(_alike(one, other), _alike(other, one)) >= MOSTLY
        for place, one in enumerate(told)
        for other in told[:place]
    )
    return nearly_the_same or bool(told_twice(told, language))


def told_twice(told: Sequence[str], language: str) -> list[tuple[int, int]]:
    """The places of a sentence and of another one that says all of it too."""
    # Our own words go first, or "Then, he left" would not be in "You thought he left"
    openings = OPENINGS[language]
    ours = [openings.last_time, openings.start, openings.then, openings.after_that]
    opening = re.compile(rf"^(?:{'|'.join(map(re.escape, ours))})\s*,\s*", re.IGNORECASE)
    plain = [opening.sub("", sentence).rstrip(".?!। ").casefold() for sentence in told]
    # Someone may well say "She left" twice in other words, so only look at whole sentences
    return [
        (number, place)
        for number, sentence in enumerate(plain)
        for place, other in enumerate(plain)
        if number != place and sentence and sentence in other
    ]


def tell_each_once(
    told: Sequence[str], written: Sequence[str], language: str, others: Container[int] = ()
) -> list[str]:
    """The sentences for these notes, with the reader's own words where Sarvam mixed them up.

    `others` are the places of notes in another language. Those we cannot compare.
    """
    mended = list(written)
    wrong = about_another_note(told, written, language)
    if language in ABOUT_THE_READER:
        # Then it is probably from something else they said, and not from this note. A very short
        # one can be told in all other words: "it scared me" as "you were scared"
        wrong |= {
            place
            for place, (note, words) in enumerate(zip(told, written, strict=True))
            if len(note.split()) > 3 and _alike(note, words) < A_LITTLE
        }
    for place in wrong:
        if place not in others and (own := said_to_you(told[place], language)):
            mended[place] = own
    for place, words in enumerate(mended):
        # Two sentences can change places. Then "you hoped" is right, but for the other note. Put
        # back at the wrong one, the recap said the title of the book twice, and the hope was gone
        note = max((told[place], *told), key=lambda note: _alike(note, words))
        if _alike(note, words) < HALF:
            # Nearly any note has a word like "very". That does not make it about that one
            note = told[place]
        if place not in others and puts_the_reader_in(note, words, language):
            # The reader's own note is always true, and needs no change if it is not about them
            mended[place] = note
    return mended


def said_to_you(note: str, language: str) -> str | None:
    """Their own note, said to them. Nothing if we cannot tell how."""
    if language in ABOUT_THE_READER:
        return told_to_you(note, language)
    own = to_you(note, language)
    return None if still_says_i(own, language) else own


def about_another_note(told: Sequence[str], written: Sequence[str], language: str) -> set[int]:
    """The sentences that tell another note than their own, or another one as well."""
    also_another = {place for _, place in told_twice(written, language)}
    wrong = set()
    for place, words in enumerate(written):
        own = _alike(told[place], words)
        if place in also_another or any(_alike(note, words) > own for note in told):
            # If two only changed places, nothing is lost
            elsewhere = [
                _alike(told[place], other) for at, other in enumerate(written) if at != place
            ]
            if max(elsewhere, default=0) < HALF:
                wrong.add(place)
    return wrong


def _alike(note: str, words: str) -> float:
    """How much of the note is in these words, from 0 to 1."""
    noted = set(WORD.findall(note.casefold()))
    return len(noted & set(WORD.findall(words.casefold()))) / max(len(noted), 1)


def _to_you(recap: str | None, language: str) -> str | None:
    return to_you(recap, language) if recap else None


def after(opening: str, words: str) -> str:
    """Start with our opening words, once.

    Sarvam mostly writes them itself. Made to, it got stuck in Tamil and Telugu.
    """
    pieces = opening.split(", ")
    # It may leave out the chapter, so look for each piece
    for piece in pieces:
        words = words.removeprefix(piece).lstrip(" ,:")
        # Their own note can start with it too, and then it said "Then, then she left"
        # And it can write "chapter" in the language's own script
        start = re.escape(piece).replace("chapter", r"\S+")
        words = re.sub(rf"^{start}[\s,]+", "", words, flags=re.IGNORECASE)
    # The end of "और आपके मन में एक सवाल रह गया था," when only the first part is our opening
    words = re.sub(r"^(?:था|थी)\s*,\s*", "", words)
    # Now and then it says the chapter again in the middle. Python does not count Indian vowel signs
    # as letters, so look for what comes after the word instead of where it ends
    if "chapter" in pieces[-1]:
        again = rf"(^|[\s,]+){re.escape(pieces[-1])},?(?=\s|[.?!।]|$)"
        words = on_one_line(re.sub(again, " ", words))
    # In English, a sentence that goes on has no capital letter
    if words.startswith(NO_CAPITAL):
        words = words[0].lower() + words[1:]
    return f"{opening}, {words}"


def once(opening: str, words: str) -> str:
    """Without "Last time" in a later sentence, because the recap has already said it."""
    if not words.startswith(opening):
        return words
    words = words.removeprefix(opening).lstrip(" ,:")
    return words[:1].upper() + words[1:]


async def ask_for_parts(
    sarvam: Sarvam,
    instructions: str,
    text: str,
    room: dict[str, int],
    spoken: str,
    others: Container[str] = (),
    can_miss: Container[str] = (),
) -> list[str] | None:
    """The parts, with at most this many sentences in each. Nothing if one is missing.

    `others` are the parts whose notes are in another language. A part that `can_miss` is empty if
    Sarvam left it out. It put two short notes in the first part, and then got stuck.
    """
    answer = await sarvam.ask(
        "recap",
        instructions=instructions,
        text=text,
        answer_shape=_shape(room, spoken, others),
        max_tokens=MAX_TOKENS,
    )
    try:
        written = PARTS.validate_python(from_json(answer, allow_partial=True))
    except ValueError:
        return None
    missing = list(room)[len(written) :]
    if any(name not in can_miss for name in missing):
        return None
    return [*map(on_one_line, written.values()), *("" for _ in missing)]


def open_question(said: list[str]) -> tuple[list[str], str | None]:
    """The last thing they asked, apart from the rest. Asked to find it, Sarvam made some up."""
    for place in range(len(said) - 1, -1, -1):
        rest = said[:place] + said[place + 1 :]
        if "?" in said[place] and rest:
            return rest, said[place]
    return said, None


def lines(notes: list[str]) -> str:
    return "\n".join(f"- {note}" for note in notes)


def _shape(room: dict[str, int], spoken: str, others: Container[str] = ()) -> dict[str, Any]:
    """The shape Sarvam 105B must answer in.

    Its names say the language, so it keeps to it. With room for more sentences, it made things
    up to fill them.
    """
    # A quotation mark would end the text too early
    one = '[^".?!।\\\\]+[.?!।]'
    # Asked to translate a note in another language, Sarvam often left it as it was. Now it cannot
    first = "[\u0900-\u0d7f]"
    if spoken == "English":
        first, one = "", '[^".?!।\\\\\u0900-\u0d7f]+[.?!]'
    parts = {
        f"{name}_in_{spoken}": {
            "type": "string",
            "pattern": f"^{first if name in others else ''}({one}){{1,{most}}}$",
        }
        for name, most in room.items()
    }
    return {
        "type": "object",
        "properties": parts,
        "required": list(parts),
        "additionalProperties": False,
    }


def split(note: str) -> list[str]:
    """Its sentences."""
    found: list[str] = []
    for sentence in re.split(r"(?<=[.?!।])\s+", note.strip()):
        if found and SHORT_FORM.search(found[-1]):
            found[-1] += f" {sentence}"
        else:
            found.append(sentence)
    return found


def sentences(note: str) -> int:
    return min(max(len(re.findall(r"[.?!।]+(?:\s|$)", note)), 1), 3)


async def notes_from(sarvam: Sarvam, session: Sequence[Entry]) -> Notes:
    """What one session's entries say, oldest first."""
    said, noted, mood = [], [], "neutral"
    words: list[str] = []
    for entry in reversed(session):
        takeaways, felt = entry.takeaways, entry.mood
        # If the reader removed them all, they stay out
        if not takeaways and not entry.edited_at:
            # Either Sarvam failed, or none of it was about the book. Trying again tells us which
            again = await write_takeaways(sarvam, entry.transcript, entry.language)
            takeaways, felt = again.takeaways, again.mood
        if takeaways:
            said += takeaways
            noted.append(entry)
            mood = felt
            # What the reader changed or removed must not come back
            if not entry.edited_at:
                words.append(on_one_line(entry.transcript))
    return Notes(said, only_chapter(noted), mood, " ".join(words)[-MOST_WORDS:])


def only_chapter(entries: Sequence[Entry]) -> str:
    """The chapter these entries are about. None if there are more, because the recap names it once,
    before the first note, and it would be wrong for some of them.
    """
    chapters = {entry.chapter for entry in entries if entry.chapter}
    return chapters.pop() if len(chapters) == 1 else ""
