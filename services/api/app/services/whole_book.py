"""Writing the recap of a whole book so far: the reader's journey, from the start to now."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import timedelta

from app.clients.sarvam import Sarvam
from app.repositories.tables import Entry
from app.services.recaps import (
    OPENINGS,
    SHORTER,
    TONES,
    Notes,
    Openings,
    Recap,
    after,
    ask_for_parts,
    best_of_two,
    lines,
    open_question,
    read_instructions,
    sentences,
    sessions,
)
from app.services.script import show
from app.services.takeaways import LANGUAGES
from app.services.voices import letters_in

INSTRUCTIONS = read_instructions("recap_parts_whole_book.md")
LONGEST_SECONDS = 45
# How many parts to use at first, and if that comes out too long
MOST_PARTS, FEWER_PARTS = 8, 6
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
    journey = [notes for session in sessions(entries, gap)[::-1] if (notes := _notes(session)).said]
    if not journey:
        return None
    spoken = await _write(sarvam, journey, language)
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
        lambda: ask(FEWER_PARTS, SHORTER),
    )


def _notes(session: Sequence[Entry]) -> Notes:
    """Only the takeaways we have. Looking for missing ones in a whole book could cost a lot."""
    noted = [entry for entry in reversed(session) if entry.takeaways]
    return Notes(
        said=[takeaway for entry in noted for takeaway in entry.takeaways],
        chapter=next((entry.chapter for entry in reversed(noted) if entry.chapter), ""),
        mood=noted[-1].mood if noted else "neutral",
    )


def _parts(journey: list[Notes], opening: Openings, most: int) -> list[Part]:
    """What each sentence is made from, spread over the whole journey."""
    stops = _spread(journey, most)
    parts = []
    for place, stop in enumerate(stops):
        # Only a number fits these words in every language, not "Prologue" or "Pages 4-10"
        chapter = opening.chapter.format(stop.chapter) if stop.chapter.isdecimal() else ""
        if place == 0:
            start = [opening.start, chapter]
        elif place == len(stops) - 1:
            start = [opening.last_time, chapter]
        elif chapter and stop.chapter != stops[place - 1].chapter:
            # "In chapter 5". Only English has capital letters
            start = [chapter[0].upper() + chapter[1:] if chapter.startswith("in ") else chapter]
        else:
            start = [opening.then]
        words = ", ".join(filter(None, start))
        notes = stop.said[:MOST_NOTES]
        # In a short journey there is room for two sentences about each part of it
        if len(stops) * 2 <= most and len(notes) > 1:
            half = len(notes) // 2
            parts += [Part(notes[:half], words), Part(notes[half:], "")]
        else:
            parts.append(Part(notes, words))
    return parts


def _spread(journey: list[Notes], most: int) -> list[Notes]:
    """At most this many, evenly apart. Always the first and the last."""
    if len(journey) <= most:
        return journey
    step = (len(journey) - 1) / (most - 1)
    return [journey[round(place * step)] for place in range(most)]
