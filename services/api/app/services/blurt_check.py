"""Looks at a blurt before anyone else can see it. What we cannot check is not posted."""

import asyncio
import logging
import re

from app.clients.sarvam import Question, Sarvam
from app.core.errors import ApiError
from app.repositories import catalogue
from app.repositories.books import SharedBook
from app.repositories.database import Sessions
from app.services import circles, popular_books

# Most checks take about a quarter of a second. The app keeps the text if it takes too long
WAIT_SECONDS = 8.0

# ".in" and ".me" are not here, because people forget the space after a full stop
LINK = re.compile(
    r"https?:|www\.|\w\.(?:com|org|net|io|dev|xyz|ly|gg)\b|\w\.\w{2,3}/", re.IGNORECASE
)
# An email address, a UPI address, or a name on another app
AT = re.compile(r"@\s?\w")
# Nine or more, in the digits of any script. Years with a comma between them are fine
PHONE_NUMBER = re.compile(r"(?:\d[\s().+-]{0,3}){9}")

ABOUT = (
    "Someone read a book and posts one short thought about it, for strangers to read. It can be in"
    " any Indian language or in English, in any letters."
)
SPOILER = Question(
    "Would this thought about a book spoil the story for someone who has not finished it?",
    yes=circles.SPOILS,
    no=circles.SAFE,
)
RUDE = Question(
    "Could this thought, or the name of its book, hurt or offend a stranger who reads it?",
    yes="It insults, threatens or mocks a person or a group, such as a religion, a caste or a"
    " gender, or it has swear words or sexual talk",
    no="It is fine for strangers. It may dislike a book, a character or how it is written, and it"
    " may talk about sad, hard or violent things in the story",
)
PRIVATE = Question(
    "Does this thought give away private details of a real person?",
    yes="It has a way to reach someone, such as a phone number, an address or a name on another"
    " app, or it names someone they know and tells something personal about them",
    no="It names only people in the book, writers or famous people, or it says how the reader"
    " feels, or it talks about family without naming them",
)
OFF_TOPIC = Question(
    "Is this clearly something else than a thought that a book could give someone?",
    yes="It advertises or sells something, asks people to follow or join, only talks about news or"
    " politics, or is random letters",
    no="It is a feeling, an opinion, an idea, a memory or a question, also a very short one, or one"
    " that does not name the book",
)
# How likely it must be. The first one is tested in circles. The others are a first guess, and
# nobody may switch Blurts on before we have tried them with the real Sarvam
LIKELY_SPOILER = circles.LOOKS_LIKE_A_SPOILER
LIKELY_RUDE = 0.5
LIKELY_PRIVATE = 0.5
# Higher, because a wrong no is worse here than one odd blurt
LIKELY_OFF_TOPIC = 0.8

logger = logging.getLogger(__name__)


async def find_book(sessions: Sessions, sent: SharedBook) -> SharedBook:
    """The book as our own list has it, so nobody can put other words or another picture in front of
    everyone. One that we do not know keeps its name, but has no cover."""
    if sent.catalogue_id:
        ours = await catalogue.find_by_ids(sessions, [sent.catalogue_id])
        row, picked = ours.get(sent.catalogue_id), popular_books.find(sent.catalogue_id)
        titles = [
            *([row.title, *row.other_titles] if row else []),
            *([picked.title] if picked else []),
        ]
        covers = [book.cover_url for book in (row, picked) if book and book.cover_url]
        known = picked or row
        if known:
            return SharedBook(
                title=sent.title if sent.title in titles else titles[0],
                author=known.author,
                cover_url=sent.cover_url if sent.cover_url in covers else next(iter(covers), None),
                catalogue_id=sent.catalogue_id,
            )
    return SharedBook(sent.title, sent.author, cover_url=None, catalogue_id=None)


def refuse_contacts(book: SharedBook, text: str) -> None:
    """Free, so it comes first."""
    typed = [text] if book.catalogue_id else [text, book.title, book.author]
    if any(kind.search(one) for one in typed for kind in (LINK, AT, PHONE_NUMBER)):
        raise _private()


async def ask(sarvam: Sarvam, book: SharedBook, text: str) -> list[float]:
    """How likely it is a spoiler, rude, private, and off topic. One request for all four."""
    named = f"{book.title}, by {book.author}" if book.author else book.title
    return await sarvam.judge_each(
        "blurts",
        about=ABOUT,
        questions=[
            Question(f"{one.ask} The book: {named}. The thought: {text}", one.yes, one.no)
            for one in (SPOILER, RUDE, PRIVATE, OFF_TOPIC)
        ],
    )


async def is_spoiler(sarvam: Sarvam, book: SharedBook, text: str) -> bool:
    """Whether the app must cover it. Refuses what nobody should see, and what we cannot check."""
    try:
        async with asyncio.timeout(WAIT_SECONDS):
            spoiler, rude, private, off_topic = await ask(sarvam, book, text)
    except (ApiError, TimeoutError):
        logger.warning("A blurt was not posted, because Sarvam did not check it")
        message = "We can't post this just now. Try again in a moment."
        raise ApiError(503, "sarvam_unavailable", message, retry=True) from None
    if rude >= LIKELY_RUDE:
        message = "This may hurt someone. Can you say it in a kinder way?"
        raise ApiError(422, "blurt_rude", message)
    if private >= LIKELY_PRIVATE:
        raise _private()
    if off_topic >= LIKELY_OFF_TOPIC:
        message = "Blurts are about books. What stayed with you?"
        raise ApiError(422, "blurt_off_topic", message)
    return spoiler >= LIKELY_SPOILER


def _private() -> ApiError:
    message = "This looks like it has private details or a link. Take them out, and it is ready."
    return ApiError(422, "blurt_private", message)
