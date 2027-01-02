"""Writing the recap of a whole book so far: the reader's journey, from the start to now."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import timedelta

from app.clients.sarvam import Sarvam
from app.repositories.tables import Entry
from app.schemas.text import on_one_line
from app.services.first_person import told_to_you
from app.services.recaps import (
    INSTRUCTIONS,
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
    once,
    only_chapter,
    open_question,
    sentences,
    sessions,
    split,
    tell_each_once,
)
from app.services.script import show
from app.services.some_time_ago import as_seen_today, fits_only_that_day, rule
from app.services.takeaways import LANGUAGES
from app.services.voices import letters_in

LONGEST_SECONDS = 45
# How many parts to use at first, and if that comes out too long
MOST_PARTS, FEWER_PARTS = 10, 7


@dataclass(frozen=True)
class Part:
    note: str
    # Empty if it goes on from the part before
    opening: str


async def write(
    sarvam: Sarvam, entries: Sequence[Entry], language: str, script: str | None, gap: timedelta
) -> Recap | None:
    """A recap of everything in the book, newest entry first. Nothing if there are no takeaways."""
    steps = sessions(entries, gap)[::-1]
    if len(steps) == 1:
        # Then each time they spoke is a step of the journey, or most of it would be lost
        steps = [[entry] for entry in reversed(steps[0])]
    return await _tell(sarvam, steps, language, script, OPENINGS[language])


async def write_session(
    sarvam: Sarvam, entries: Sequence[Entry], language: str, script: str | None, gap: timedelta
) -> Recap | None:
    """A recap of one session, from its entries, newest first. Nothing if there are no takeaways.

    From its start to its end, like a small book. The recap of the last time keeps only the newest
    notes, and begins with "last time". It can be weeks old, so it never says "tomorrow".
    """
    steps = [[entry] for entry in reversed(entries)]
    opening = replace(OPENINGS[language], start=OPENINGS[language].that_time)
    return await _tell(sarvam, steps, language, script, opening, some_time_ago=True)


async def _tell(
    sarvam: Sarvam,
    steps: Sequence[Sequence[Entry]],
    language: str,
    script: str | None,
    opening: Openings,
    *,
    some_time_ago: bool = False,
) -> Recap | None:
    """The steps of a journey as one story, the oldest first."""
    journey = [notes for step in steps if (notes := _notes(step)).said]
    if not journey:
        return None
    spoken = await _write(sarvam, journey, language, opening, some_time_ago)
    [shown] = await show(sarvam, [spoken], script)
    return Recap(spoken, shown, mood=journey[-1].mood)


async def _write(
    sarvam: Sarvam, journey: list[Notes], language: str, opening: Openings, some_time_ago: bool
) -> str:
    """One sentence for each note, with the same rules as for the last time.

    Asked to choose from the notes of each session itself, Sarvam lost who "he" was, and wrote "you
    thought" before facts.
    """
    spoken = LANGUAGES[language]
    newest = journey[-1]
    said, question = open_question(newest.said)
    journey = [*journey[:-1], Notes(said, newest.chapter, newest.mood, newest.words)]
    everything = " ".join(filter(None, (notes.words for notes in journey)))[-MOST_WORDS:]

    async def ask(most_parts: int, more: str) -> str | None:
        parts = _parts(journey, opening, most_parts)
        told = [part.note for part in parts]
        openings = [part.opening for part in parts]
        if question:
            told.append(question)
            openings.append(opening.question)
        others = {place for place, note in enumerate(told) if mixes_languages(note, language)}
        # A question stays as they asked it. We say that it was theirs
        old = range(len(parts)) if some_time_ago else range(0)
        changes = others | {place for place in old if fits_only_that_day(told[place], language)}
        ready = [
            None if place in changes else told_to_you(note, language)
            for place, note in enumerate(told)
        ]
        # Often their own notes need nothing more. Then there is nothing to ask, or to get wrong
        if left := [place for place, words in enumerate(ready) if not words]:
            answer = await ask_sarvam(told, openings, left, others, more)
            if answer is None:
                return None
            for place, words in zip(left, answer, strict=True):
                ready[place] = words
        written = tell_each_once(told, [words or "" for words in ready], language, others)
        for place in old:
            written[place] = as_seen_today(written[place], language)
        return " ".join(
            after(start, words) if start else _going_on(words, opening)
            for start, words in zip(openings, written, strict=True)
        )

    async def ask_sarvam(
        told: list[str], openings: list[str], left: list[int], others: set[int], more: str
    ) -> list[str] | None:
        """Only for the notes that are left. With all of them, it copied some as they were."""
        # The question is always the last one
        asks = question is not None and left[-1] == len(told) - 1
        names = [f"note_{number}" for number in range(1, len(left) + 1)]
        room = dict.fromkeys(names, 1)
        notes = in_one_language([told[place] for place in left], language)
        text = f"Write in {spoken}. Tone: {TONES.get(newest.mood, 'plain and friendly')}.\n"
        if question and asks:
            del room[names[-1]]
            names[-1] = "question"
            room["question"] = sentences(question)
        if plain := notes[:-1] if asks else notes:
            text += f"\nNotes from last time:\n{lines(plain)}\n"
        if asks:
            text += f"\nNote for question:\n{lines(notes[-1:])}\n"
        if everything:
            text += f"\nEverything they said, so you know who is who:\n{everything}\n"
        if some_time_ago:
            text += rule(language)
        text += '\nTalk to the reader as "you". Never say "I" or "my".'
        starts = [
            f"{name}: {openings[at]}," for name, at in zip(names, left, strict=True) if openings[at]
        ]
        if starts:
            text += "\n\nOpening words:\n" + "\n".join(starts)
        other_names = {name for name, at in zip(names, left, strict=True) if at in others}
        return await ask_for_parts(sarvam, INSTRUCTIONS, text + more, room, spoken, other_names)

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
    """One sentence for each note, so nothing is left out until there are too many."""
    said = [
        (place, number, note)
        for place, step in enumerate(journey)
        for number, note in enumerate(said for note in step.said for said in split(note))
    ]
    # The first notes of a step say who it is about. Without them, "She said nothing" says little
    kept = {len(said) - 1}
    for turn in range(max(number for _, number, _ in said) + 1):
        rest = [at for at, (_, number, _) in enumerate(said) if number == turn and at not in kept]
        if room := most - len(kept):
            kept.update(_spread(rest, room))
    parts: list[Part] = []
    stops: list[int] = []
    for place, _, note in (said[at] for at in sorted(kept)):
        goes_on = place in stops
        if not goes_on:
            stops.append(place)
        words = "" if goes_on else _start([journey[stop] for stop in stops], opening)
        parts.append(Part(note, words))
    return parts


def _going_on(words: str, opening: Openings) -> str:
    """Without a "Then," of Sarvam's own. Ours say where the next session begins."""
    for start in (opening.start, opening.then, opening.after_that, opening.last_time):
        if words.startswith(f"{start},"):
            return once(start, words)
    return words


def _start(stops: list[Notes], opening: Openings) -> str:
    """How the newest of these stops begins. Never with "last time": here it is all one story, and
    that breaks it.
    """
    chapter = _chapter(stops[-1], opening)
    if len(stops) == 1:
        return ", ".join(filter(None, [opening.start, chapter]))
    if chapter and stops[-1].chapter != stops[-2].chapter:
        # "In chapter 5". Only English has capital letters
        return chapter[0].upper() + chapter[1:] if chapter.startswith("in ") else chapter
    # In turns, or a long journey says "then" each time
    return opening.after_that if len(stops) % 2 else opening.then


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
