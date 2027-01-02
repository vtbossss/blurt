"""Database tables. After a change here, run `make db-migration name=...`."""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    LargeBinary,
    MetaData,
    String,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Fixed names, so a later migration can find and change these
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
        }
    )


class Reader(Base):
    """Someone using Blurt. Everyone starts as a guest: no name, no email."""

    __tablename__ = "readers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # Not used any more, and always empty. See `Token`. The version before needs the column, so it
    # goes in a later update
    token_hash: Mapped[str | None] = mapped_column(String(64), unique=True)
    # Empty means automatic: follow the language the reader speaks
    language: Mapped[str | None]
    script: Mapped[str | None]
    # "woman" or "man". Empty until they choose, which plays a woman's voice
    voice: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Token(Base):
    """What one device shows to open a journal. Several can open the same one."""

    __tablename__ = "tokens"

    # The token itself is never saved
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), index=True
    )


class Email(Base):
    """How someone finds their journal again on another device. Guests have none."""

    __tablename__ = "emails"

    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True
    )
    # As they typed it
    address: Mapped[str] = mapped_column(String(254))
    # The same for every way to write it, so one inbox has one journal. See services/inbox.py
    inbox: Mapped[str] = mapped_column(String(254), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Book(Base):
    """A book in one reader's journal. Two readers of the same book each have their own row."""

    __tablename__ = "books"
    __table_args__ = (UniqueConstraint("reader_id", "same_book"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reader_id: Mapped[UUID] = mapped_column(ForeignKey("readers.id", ondelete="CASCADE"))
    title: Mapped[str]
    author: Mapped[str]
    # Both are empty for a book added by hand
    cover_url: Mapped[str | None]
    catalogue_id: Mapped[str | None]
    # The same for the same book, so it cannot be saved twice. Made in services/books.py
    same_book: Mapped[str] = mapped_column(String(64))
    # Only from friends. A circle about this book still shows it
    hidden_from_friends: Mapped[bool] = mapped_column(server_default=false())
    # How many pages their own copy has. Empty if they did not say, and then the catalogue's counts
    pages: Mapped[int | None]
    # Empty until the first entry
    last_read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CatalogueBook(Base):
    """A book that anyone may search for. It says nothing about our readers: never who searched, or
    what they typed."""

    __tablename__ = "catalogue"
    __table_args__ = (
        # Finds words that look alike, and the start of a word
        Index(
            "ix_catalogue_words",
            "words",
            postgresql_using="gin",
            postgresql_ops={"words": "gin_trgm_ops"},
        ),
    )

    # Open Library's own ID, such as "/works/OL26112603W"
    catalogue_id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str]
    # Also what it is called in other languages: "O Alquimista" for "The Alchemist"
    other_titles: Mapped[list[str]] = mapped_column(ARRAY(String))
    author: Mapped[str]
    cover_url: Mapped[str | None]
    # How many people there have it on a list. Popular books come first
    readers: Mapped[int]
    editions: Mapped[int]
    # The middle one of all its editions. Empty if nobody there knows
    pages: Mapped[int | None]
    # Every title, and then all of it with the author, in plain small letters. See services/words.py
    title_words: Mapped[list[str]] = mapped_column(ARRAY(String))
    words: Mapped[str]


class Refresh(Base):
    """When something that we refresh from time to time was last done."""

    __tablename__ = "refreshes"

    name: Mapped[str] = mapped_column(primary_key=True)
    done_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BookIdeas(Base):
    """Ideas of a book that Sarvam wrote from a public page. It says nothing about any reader."""

    __tablename__ = "book_ideas"

    catalogue_id: Mapped[str] = mapped_column(primary_key=True)
    # The page they are from. Empty if we found none
    page: Mapped[str | None]
    # Empty if the page explains none, so that we never pay for the same book again
    ideas: Mapped[list[str]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Entry(Base):
    """What a reader said once about a book. The recording itself is never saved."""

    __tablename__ = "entries"
    __table_args__ = (UniqueConstraint("book_id", "client_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    book_id: Mapped[UUID] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"))
    # The app's own name for the recording, so sending it twice saves it once
    client_id: Mapped[str]
    # Empty if the reader did not say where they are
    chapter: Mapped[str]
    # Where they stopped. Empty if they did not say
    page: Mapped[int | None]
    # How much of the book, from 1 to 100, if they said it that way: 50 for "I'm halfway"
    percent: Mapped[int | None]
    # Our suggestion, from the story. Empty after they said yes or no to it
    at_least: Mapped[int | None]
    # Which event of our map of this book they told, in our words and never theirs. With their own
    # page, it shows us where in the book that event really is. See services/story.py
    event: Mapped[str | None] = mapped_column(index=True)
    # Written instead of spoken
    typed: Mapped[bool] = mapped_column(server_default=false())
    language: Mapped[str | None]
    # The way Saaras wrote it: Indian words in their own script
    transcript: Mapped[str]
    # The same words in the script the reader likes to see
    transcript_shown: Mapped[str]
    takeaways: Mapped[list[str]] = mapped_column(JSONB)
    mood: Mapped[str]
    # If they told something that the book teaches, so the app can offer to check it
    has_idea: Mapped[bool] = mapped_column(server_default=false())
    # They tapped "New journal", so it begins a session, also minutes after the last one
    new_session: Mapped[bool] = mapped_column(server_default=false())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Empty until the reader corrects the takeaways
    edited_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Profile(Base):
    """What a reader says about themselves. Without a row, they have not said anything yet."""

    __tablename__ = "profiles"

    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True
    )
    name: Mapped[str] = mapped_column(server_default="")
    line: Mapped[str] = mapped_column(server_default="")
    # Text, so a new colour needs no migration. Empty means the same as the app
    card_colours: Mapped[str | None]
    card_picture: Mapped[str] = mapped_column(server_default="books")


class Pin(Base):
    """A phrase on the reader's own page. It is a copy, so correcting its entry does not change it.
    Postgres deletes it together with its entry."""

    __tablename__ = "pins"
    __table_args__ = (UniqueConstraint("reader_id", "client_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reader_id: Mapped[UUID] = mapped_column(ForeignKey("readers.id", ondelete="CASCADE"))
    # The app's own name for the pin, so sending it twice saves it once
    client_id: Mapped[str]
    text: Mapped[str]
    # The title and author are kept too, so it can always name its book. All empty if it has none
    book_id: Mapped[UUID | None] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"))
    book_title: Mapped[str | None]
    book_author: Mapped[str | None]
    # Empty if they typed it
    entry_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("entries.id", ondelete="CASCADE"), index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Circle(Base):
    """A few people who read one book together. The book is a copy, and on nobody's shelf."""

    __tablename__ = "circles"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # Empty for two people
    name: Mapped[str | None]
    title: Mapped[str]
    author: Mapped[str]
    cover_url: Mapped[str | None]
    catalogue_id: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CircleMember(Base):
    """Someone in a circle. The one with the lowest place started it, or took over."""

    __tablename__ = "circle_members"

    circle_id: Mapped[UUID] = mapped_column(
        ForeignKey("circles.id", ondelete="CASCADE"), primary_key=True
    )
    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    place: Mapped[int]
    # They see only what is shared from then on
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Thought(Base):
    """A takeaway that someone shared. A copy, so correcting its entry does not change it. Postgres
    deletes it together with its entry, and when its author is no longer in the circle."""

    __tablename__ = "thoughts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["circle_id", "author_id"],
            ["circle_members.circle_id", "circle_members.reader_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("circle_id", "entry_id", "same_text"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    circle_id: Mapped[UUID]
    author_id: Mapped[UUID]
    entry_id: Mapped[UUID] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"), index=True)
    text: Mapped[str]
    # A hash, because Postgres cannot index a very long text
    same_text: Mapped[str] = mapped_column(String(64))
    # It may give away the story, so the app covers it until a tap
    hidden: Mapped[bool]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BlurtName(Base):
    """Someone who has posted a blurt. The number stands for a made-up name, such as "Sleepy
    Peacock"."""

    __tablename__ = "blurt_names"

    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True
    )
    number: Mapped[int] = mapped_column(unique=True)


class Blurt(Base):
    """A short thought about a book that everyone can read. Only the newest ones are kept."""

    __tablename__ = "blurts"
    __table_args__ = (UniqueConstraint("author_id", "client_id"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # The order they came in. Two can have the same time
    number: Mapped[int] = mapped_column(BigInteger, Identity(always=True), unique=True)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("blurt_names.reader_id", ondelete="CASCADE"))
    client_id: Mapped[str] = mapped_column(String(64))
    title: Mapped[str]
    author: Mapped[str]
    cover_url: Mapped[str | None]
    catalogue_id: Mapped[str | None]
    text: Mapped[str]
    # Empty if we do not know it
    language: Mapped[str | None]
    # The app covers it until a tap
    spoiler: Mapped[bool]
    # "shown", or "hidden" after enough reports. "kept" means that we looked at it and it is fine,
    # so reports do not hide it again
    status: Mapped[str] = mapped_column(server_default="shown")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class BlurtFelt(Base):
    """Someone felt a blurt too. Once for each reader."""

    __tablename__ = "blurt_felt"

    blurt_id: Mapped[UUID] = mapped_column(
        ForeignKey("blurts.id", ondelete="CASCADE"), primary_key=True
    )
    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class BlurtReport(Base):
    """Someone finds that a blurt should not be there. They do not see it again."""

    __tablename__ = "blurt_reports"

    blurt_id: Mapped[UUID] = mapped_column(
        ForeignKey("blurts.id", ondelete="CASCADE"), primary_key=True
    )
    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    reason: Mapped[str]


class HiddenPerson(Base):
    """A reader does not want to see blurts of this person, who never knows."""

    __tablename__ = "hidden_people"

    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True
    )
    person_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Friendship(Base):
    """One person's friend. Two friends have two rows, one for each side."""

    __tablename__ = "friendships"

    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True
    )
    friend_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Invite(Base):
    """A link that makes someone a friend."""

    __tablename__ = "invites"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), index=True
    )
    # Empty for one that only makes a friend
    circle_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("circles.id", ondelete="CASCADE"), index=True
    )
    # The code itself is never saved
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    # Cancelling it sets this to now
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class InviteUse(Base):
    """Who accepted an invite, so that one link cannot bring in everyone."""

    __tablename__ = "invite_uses"

    invite_id: Mapped[UUID] = mapped_column(
        ForeignKey("invites.id", ondelete="CASCADE"), primary_key=True
    )
    reader_id: Mapped[UUID] = mapped_column(
        ForeignKey("readers.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class Recap(Base):
    """The newest recap of a book or of one session, with its sound. Changing or deleting an entry
    deletes all of its book.
    """

    __tablename__ = "recaps"
    # A book has one of each scope, and one for each session
    __table_args__ = (
        UniqueConstraint("book_id", "scope", "first_entry_id", postgresql_nulls_not_distinct=True),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    book_id: Mapped[UUID] = mapped_column(ForeignKey("books.id", ondelete="CASCADE"))
    scope: Mapped[str]
    language: Mapped[str]
    # In the language's own script. Only the voice gets it, never the app
    text_spoken: Mapped[str]
    text_shown: Mapped[str]
    # An MP3 of up to about 450 KB. Only loaded when someone plays it
    audio: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    seconds: Mapped[float]
    # Who speaks it, and how they felt. Empty for recaps from before Dec 27, 2026
    voice: Mapped[str | None]
    mood: Mapped[str | None]
    # If the book has a newer entry than this, the recap is out of date
    newest_entry_id: Mapped[UUID]
    # Where the session begins. Only for the recap of one session
    first_entry_id: Mapped[UUID | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RecapFeedback(Base):
    """What someone did not like about a recap, for our private dashboard. Never who, what the recap
    said, or at what time.
    """

    __tablename__ = "recap_feedback"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    day: Mapped[date] = mapped_column(Date)
    reason: Mapped[str]
    scope: Mapped[str]
    language: Mapped[str]
    voice: Mapped[str | None]
    mood: Mapped[str | None]


class Feedback(Base):
    """What someone thinks of Blurt, for our private dashboard. They wrote it for us to read. Never
    who, or at what time. Deleted after 90 days."""

    __tablename__ = "feedback"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    day: Mapped[date] = mapped_column(Date)
    feeling: Mapped[str | None]
    words: Mapped[str | None]


class RequestRow(Base):
    """One request, for our private dashboard. Never what was in it."""

    __tablename__ = "requests"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # Emptied when the reader is deleted
    reader_id: Mapped[UUID | None] = mapped_column(ForeignKey("readers.id", ondelete="SET NULL"))
    endpoint: Mapped[str]
    status: Mapped[int]
    error_code: Mapped[str | None]
    milliseconds: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class SarvamCallRow(Base):
    """One call to Sarvam, and how much it used. The names are in core/usage.py."""

    __tablename__ = "sarvam_calls"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    reader_id: Mapped[UUID | None] = mapped_column(ForeignKey("readers.id", ondelete="SET NULL"))
    job: Mapped[str]
    model: Mapped[str]
    fake: Mapped[bool]
    unit: Mapped[str]
    amount_in: Mapped[float]
    amount_out: Mapped[float | None]
    language: Mapped[str | None]
    result: Mapped[str]
    # Paid by our backup account, so it does not count for the credits of the first
    backup: Mapped[bool] = mapped_column(server_default=false())
    milliseconds: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class ServerCheck(Base):
    """How the live server was doing, every 5 minutes. `server.sh check-up` writes these, not the
    backend, so a broken backend is written down too. Laptops have none."""

    __tablename__ = "server_checks"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # Whether each one answered through the proxy, the way people reach it
    backend_up: Mapped[bool]
    app_up: Mapped[bool]
    # From 0 to 1, for the whole server. Other apps use it too
    memory_used: Mapped[float]
    disk_used: Mapped[float]
    # Since the newest backup, and since its newest copy in Oracle. Empty if there is none
    backup_hours: Mapped[float | None]
    copy_hours: Mapped[float | None]
    backend_version: Mapped[str | None]
    app_version: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class SpeechUse(Base):
    """Seconds of speech used in a day, for the daily limits. Old days are deleted."""

    __tablename__ = "speech_use"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    # A reader's ID, or "everyone"
    who: Mapped[str] = mapped_column(primary_key=True)
    amount: Mapped[float] = mapped_column("seconds")


class PhotoUse(Base):
    """Photos of a page that Sarvam read in a day, for the daily limits. Old days are deleted."""

    __tablename__ = "photo_use"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    # A reader's ID, or "everyone"
    who: Mapped[str] = mapped_column(primary_key=True)
    amount: Mapped[float] = mapped_column("photos")


class RecapUse(Base):
    """New recaps made in a day, for the daily limits. Old days are deleted."""

    __tablename__ = "recap_use"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    # A reader's ID, or "everyone"
    who: Mapped[str] = mapped_column(primary_key=True)
    amount: Mapped[float] = mapped_column("recaps")
