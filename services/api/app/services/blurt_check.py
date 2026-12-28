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
    yes="It has a way to reach someone, such as an address, a name on another app, or a phone"
    " number, also when the digits are written as words in any language. Or it names someone they"
    " know and tells something personal about them",
    no="It names only people in the book, writers or famous people, or it says how the reader"
    " feels, or it talks about family without naming them",
)
OFF_TOPIC = Question(
    "Is this an advert, a call to follow, join or vote, or random letters, and not a thought from"
    " someone who reads?",
    yes="It sells or advertises something, offers money, asks strangers to follow, call or vote,"
    " only talks about sport, news or politics, or is random letters without a meaning",
    no="It is a feeling, an opinion, an idea or a question, also a very short one. Or it is a"
    " memory, such as who read the book to them, their family, their work or their village. It"
    " need not name the book",
)
# How likely it must be. The first one is tested in circles. In our tries on Dec 29, 2026, with
# made-up blurts in 11 languages, good ones had at most 0.25 for rude, 0.29 for private and 0.12 for
# off topic. Of 24 new ones, tried after we chose these, it missed 2 of 10 bad ones. So reports
# stay important. `make api-blurt-samples` tries them again
LIKELY_SPOILER = circles.LOOKS_LIKE_A_SPOILER
LIKELY_RUDE = 0.5
LIKELY_PRIVATE = 0.5
# It also finds most of the phone numbers in words that the private question misses
LIKELY_OFF_TOPIC = 0.4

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
    # A heart alone is fine, but Sarvam takes it for letters without a meaning
    if off_topic >= LIKELY_OFF_TOPIC and any(letter.isalpha() for letter in text):
        message = "Blurts are about books. What stayed with you?"
        raise ApiError(422, "blurt_off_topic", message)
    return spoiler >= LIKELY_SPOILER


def _private() -> ApiError:
    message = "This looks like it has private details or a link. Take them out, and it is ready."
    return ApiError(422, "blurt_private", message)
