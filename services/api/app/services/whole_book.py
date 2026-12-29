"""Writing the recap of a whole book so far: the reader's journey, from the start to now."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

from app.clients.sarvam import Sarvam
from app.repositories.tables import Entry
from app.schemas.text import on_one_line
from app.services.first_person import WORD, still_says_i, to_you, told_to_you, without_i
from app.services.recaps import INSTRUCTIONS as ONE_SITTING
from app.services.recaps import (
    MOST_WORDS,
    OPENINGS,
    SHORTER,
    TONES,
    Notes,
    Openings,
    Recap,
    after,
    ask_for_parts,
    best_of_two,
    in_one_language,
    lines,
    mixes_languages,
    only_chapter,
    open_question,
    read_instructions,
    sentences,
    sessions,
    split,
    told_twice,
)
from app.services.script import show
from app.services.takeaways import LANGUAGES
from app.services.voices import letters_in

INSTRUCTIONS = read_instructions("recap_parts_whole_book.md")
LONGEST_SECONDS = 45
# How many parts to use at first, and if that comes out too long
MOST_PARTS, FEWER_PARTS = 8, 6
HALF = 0.5
# In each part, so a long journal does not cost more and more
MOST_NOTES = 10


@dataclass(frozen=True)
class Part:
    notes: list[str]
    # Empty if it goes on from the part before
    opening: str


async def write(
    sarvam: Sarvam, entries: Sequence[Entry], language: str, script: str | None, gap: timedelta
) -> Recap | None:
    """A recap of everything in the book, newest entry first. Nothing if there are no takeaways."""
    sittings = sessions(entries, gap)[::-1]
    write_words = _write
    if len(sittings) == 1:
        # Then each time they spoke is a step of the journey, or most of it would be lost
        sittings = [[entry] for entry in reversed(sittings[0])]
        write_words = _write_one_sitting
    journey = [notes for sitting in sittings if (notes := _notes(sitting)).said]
    if not journey:
        return None
    spoken = await write_words(sarvam, journey, language)
    [shown] = await show(sarvam, [spoken], script)
    return Recap(spoken, shown, mood=journey[-1].mood)


async def _write(sarvam: Sarvam, journey: list[Notes], language: str) -> str:
    spoken, opening = LANGUAGES[language], OPENINGS[language]
    newest = journey[-1]
    said, question = open_question(newest.said)
    journey = [*journey[:-1], Notes(said, newest.chapter, newest.mood)]

    async def ask(most_parts: int, more: str) -> str | None:
        parts = _parts(journey, opening, most_parts)
        room = {f"part_{number}": 1 for number in range(1, len(parts) + 1)}
        text = f"Write in {spoken}. Tone: {TONES.get(newest.mood, 'plain and friendly')}.\n"
        for name, part in zip(room, parts, strict=True):
            start = f" Opening words: {part.opening}," if part.opening else ""
            text += f"\nNotes for {name}.{start}\n{lines(part.notes)}\n"
        openings = [part.opening for part in parts]
        if question:
            text += (
                f"\nNote for question. Opening words: {opening.question},\n{lines([question])}\n"
            )
            room["question"] = sentences(question)
            openings.append(opening.question)
        text += '\nTalk to the reader as "you". Never say "I" or "my".'
        written = await ask_for_parts(sarvam, INSTRUCTIONS, text + more, room, spoken)
        if written is None:
            return None
        return " ".join(
            after(start, words) if start else words
            for start, words in zip(openings, written, strict=True)
        )

    return await best_of_two(
        language,
        letters_in(LONGEST_SECONDS, language, newest.mood),
        lambda more: ask(MOST_PARTS, more),
        lambda more: ask(FEWER_PARTS, SHORTER + more),
    )


async def _write_one_sitting(sarvam: Sarvam, journey: list[Notes], language: str) -> str:
    """The same rules as for the last time, because it was. But this one starts at the beginning."""
    spoken, opening = LANGUAGES[language], OPENINGS[language]
    newest = journey[-1]
    said, question = open_question(newest.said)
    journey = [*journey[:-1], Notes(said, newest.chapter, newest.mood, newest.words)]
    everything = " ".join(filter(None, (notes.words for notes in journey)))[-MOST_WORDS:]

    async def ask(most_parts: int, more: str) -> str | None:
        parts = _parts_of_one_sitting(journey, opening, most_parts)
        told = [part.notes[0] for part in parts]
        openings = [part.opening for part in parts]
        if question:
            told.append(question)
            openings.append(opening.question)
        others = {place for place, note in enumerate(told) if mixes_languages(note, language)}
        ready = [
            None if place in others else told_to_you(note, language)
            for place, note in enumerate(told)
        ]
        # Often their own notes need nothing more. Then there is nothing to ask, or to get wrong
        written = [words for words in ready if words]
        if len(written) < len(told):
            answer = await ask_sarvam(told, openings, others, more)
            if answer is None:
                return None
            written = [mine or words for mine, words in zip(ready, answer, strict=True)]
            for place in _about_another_note(told, written, language) - others:
                own = without_i(to_you(told[place], language), language)
                if not still_says_i(own, language):
                    written[place] = own
        return " ".join(
            after(start, words) if start else words
            for start, words in zip(openings, written, strict=True)
        )

    async def ask_sarvam(
        told: list[str], openings: list[str], others: set[int], more: str
    ) -> list[str] | None:
        names = [f"note_{number}" for number in range(1, len(told) + 1)]
        room = dict.fromkeys(names, 1)
        notes = in_one_language(told, language)
        text = f"Write in {spoken}. Tone: {TONES.get(newest.mood, 'plain and friendly')}.\n"
        if question:
            names[-1] = "question"
            del room[f"note_{len(told)}"]
            room["question"] = sentences(question)
            text += f"\nNotes from last time:\n{lines(notes[:-1])}\n"
            text += f"\nNote for question:\n{lines(notes[-1:])}\n"
        else:
            text += f"\nNotes from last time:\n{lines(notes)}\n"
        if everything:
            text += f"\nEverything they said, so you know who is who:\n{everything}\n"
        text += '\nTalk to the reader as "you". Never say "I" or "my".'
        text += "\n\nOpening words:\n"
        text += "\n".join(
            f"{name}: {words}," for name, words in zip(names, openings, strict=True) if words
        )
        other_names = {names[place] for place in others}
        return await ask_for_parts(sarvam, ONE_SITTING, text + more, room, spoken, other_names)

    return await best_of_two(
        language,
        letters_in(LONGEST_SECONDS, language, newest.mood),
        lambda more: ask(MOST_PARTS, more),
        lambda more: ask(FEWER_PARTS, SHORTER + more),
    )


def _notes(session: Sequence[Entry]) -> Notes:
    """Only the takeaways we have. Looking for missing ones in a whole book could cost a lot."""
    noted = [entry for entry in reversed(session) if entry.takeaways]
    return Notes(
        said=[takeaway for entry in noted for takeaway in entry.takeaways],
        chapter=only_chapter(noted),
        mood=noted[-1].mood if noted else "neutral",
        # What the reader changed or removed must not come back
        words=" ".join(on_one_line(entry.transcript) for entry in noted if not entry.edited_at),
    )


def _parts(journey: list[Notes], opening: Openings, most: int) -> list[Part]:
    """What each sentence is made from, spread over the whole journey."""
    stops = _spread(journey, most)
    parts = []
    for place, stop in enumerate(stops):
        if 0 < place == len(stops) - 1:
            words = ", ".join(filter(None, [opening.last_time, _chapter(stop, opening)]))
        else:
            words = _start(stops, place, opening)
        notes = stop.said[:MOST_NOTES]
        # In a short journey there is room for two sentences about each part of it
        if len(stops) * 2 <= most and len(notes) > 1:
            half = len(notes) // 2
            parts += [Part(notes[:half], words), Part(notes[half:], "")]
        else:
            parts.append(Part(notes, words))
    return parts


def _parts_of_one_sitting(journey: list[Notes], opening: Openings, most: int) -> list[Part]:
    """One sentence for each note, so nothing is left out until there are too many.

    None of them was "last time", because it was all the same time.
    """
    parts = [
        (number, Part([note], _start(journey, place, opening) if number == 0 else ""))
        for place, stop in enumerate(journey)
        for number, note in enumerate(said for note in stop.said for said in split(note))
    ]
    # The first notes of an entry say who it is about. Without them, "She said nothing" says little
    kept = {len(parts) - 1}
    for turn in range(max(number for number, _ in parts) + 1):
        rest = [at for at, (number, _) in enumerate(parts) if number == turn and at not in kept]
        if room := most - len(kept):
            kept.update(_spread(rest, room))
    return [parts[at][1] for at in sorted(kept)]


def _about_another_note(told: list[str], written: list[str], language: str) -> set[int]:
    """The sentences that tell another note than their own, or another one as well."""
    also_another = {place for _, place in told_twice(written, language)}
    wrong = set()
    for place, words in enumerate(written):
        own = _alike(told[place], words)
        if place in also_another or any(_alike(note, words) > own for note in told):
            # If two only changed places, nothing is lost
            elsewhere = [_alike(told[place], other) for other in written if other is not words]
            if max(elsewhere, default=0) < HALF:
                wrong.add(place)
    return wrong


def _alike(note: str, words: str) -> float:
    """How much of the note is in these words, from 0 to 1."""
    noted = set(WORD.findall(note.casefold()))
    return len(noted & set(WORD.findall(words.casefold()))) / max(len(noted), 1)


def _start(stops: list[Notes], place: int, opening: Openings) -> str:
    chapter = _chapter(stops[place], opening)
    if place == 0:
        return ", ".join(filter(None, [opening.start, chapter]))
    if chapter and stops[place].chapter != stops[place - 1].chapter:
        # "In chapter 5". Only English has capital letters
        return chapter[0].upper() + chapter[1:] if chapter.startswith("in ") else chapter
    return opening.then


def _chapter(stop: Notes, opening: Openings) -> str:
    """Only a number fits these words in every language, not "Prologue" or "Pages 4-10"."""
    return opening.chapter.format(stop.chapter) if stop.chapter.isdecimal() else ""


def _spread[T](journey: list[T], most: int) -> list[T]:
    """At most this many, evenly apart. Always the first and the last."""
    if len(journey) <= most:
        return journey
    if most == 1:
        return journey[-1:]
    step = (len(journey) - 1) / (most - 1)
    return [journey[round(place * step)] for place in range(most)]
