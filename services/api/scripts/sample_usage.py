"""Fills a separate database with made-up numbers, to see how the dashboard looks.

Only `make dashboard` on a laptop runs this. It never touches Blurt's own database, and the
live server does not have this file.
"""

import os
import random
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from alembic import command
from alembic.config import Config
from sqlalchemy import NullPool, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.settings import load_settings
from app.dashboard_login import allow_dashboard
from app.repositories.tables import (
    Feedback,
    PhotoUse,
    Reader,
    RecapFeedback,
    RecapUse,
    RequestRow,
    SarvamCallRow,
    ServerCheck,
    SpeechUse,
)
from app.services.limits import EVERYONE, today

DATABASE = "blurt_sample"
DAYS = 30
LANGUAGES = {"hi-IN": 40, "en-IN": 22, "ta-IN": 14, "bn-IN": 10, "ml-IN": 8, "mr-IN": 6}
ENTRY = "POST /v1/books/{book_id}/entries"
RECAP = "POST /v1/books/{book_id}/recaps"
CHECK = "POST /v1/books/{book_id}/checks"
PHOTO = "POST /v1/books/{book_id}/checks/photo"

FEELINGS = {"love_it": 6, "okay": 3, "not_for_me": 1}
WORDS = ["The recap felt like me.", "Please add a dark theme.", None, None, None]
REASONS = {"too_formal": 5, "odd_voice": 3, "not_what_i_said": 1}

type Row = RequestRow | SarvamCallRow
pick = random.Random(7)


def milliseconds(usual: int) -> int:
    """Mostly near the usual time, and now and then much slower."""
    return int(usual * pick.lognormvariate(0, 0.35))


def call(reader: UUID, when: datetime, job: str, result: str = "ok") -> SarvamCallRow:
    unit, amount_in, amount_out, usual = {
        "speech": ("seconds", round(pick.uniform(5, 29), 2), None, 2200),
        "takeaways": ("tokens", pick.randint(300, 900), pick.randint(60, 250), 1800),
        "recap": ("tokens", pick.randint(700, 1100), pick.randint(60, 250), 800),
        "voice": ("characters", pick.randint(100, 450), None, 3000),
        "check": ("tokens", pick.randint(700, 1100), 0, 700),
        "question": ("tokens", pick.randint(500, 700), pick.randint(20, 60), 900),
        "words": ("tokens", pick.randint(200, 350), pick.randint(60, 200), 1100),
        "photo": ("pages", 1, None, 400),
        "page": ("tokens", pick.randint(500, 1200), pick.randint(80, 160), 1300),
    }[job]
    return SarvamCallRow(
        reader_id=reader,
        job=job,
        model="made-up",
        fake=False,
        unit=unit,
        amount_in=amount_in,
        amount_out=amount_out,
        language=pick.choices(list(LANGUAGES), list(LANGUAGES.values()))[0]
        if job in {"speech", "voice"}
        else None,
        result=result,
        milliseconds=20_000 if result == "no_answer" else milliseconds(usual),
        created_at=when,
    )


def request(
    reader: UUID | None, when: datetime, endpoint: str, status: int, error: str | None, usual: int
) -> RequestRow:
    return RequestRow(
        reader_id=reader,
        endpoint=endpoint,
        status=status,
        error_code=error,
        milliseconds=milliseconds(usual),
        created_at=when,
    )


def speak(reader: UUID, when: datetime) -> list[Row]:
    problem = pick.random()
    if problem < 0.04:
        return [request(reader, when, ENTRY, 422, "no_speech", 2500), call(reader, when, "speech")]
    if problem < 0.06:
        return [request(reader, when, ENTRY, 413, "audio_too_long", 200)]
    if problem < 0.09:
        result = pick.choice(["busy", "busy", "no_answer"])
        return [
            request(reader, when, ENTRY, 503, "sarvam_unavailable", 9000),
            call(reader, when, "speech", result),
        ]
    return [
        request(reader, when, ENTRY, 201, None, 4500),
        *(call(reader, when, "speech") for _ in range(pick.choice([1, 1, 2]))),
        call(reader, when, "takeaways"),
    ]


def check(reader: UUID, when: datetime) -> list[Row]:
    if pick.random() < 0.2:
        # One photo in five is not a page
        if pick.random() < 0.2:
            return [
                request(reader, when, PHOTO, 422, "photo_unreadable", 3500),
                call(reader, when, "photo"),
            ]
        photo_steps = ("photo", "page", "check", "words")
        return [
            request(reader, when, PHOTO, 200, None, 6500),
            *(call(reader, when, step) for step in photo_steps),
        ]
    steps = pick.choice([("check", "words"), ("question",)])
    return [
        request(reader, when, CHECK, 200, None, 1900),
        *(call(reader, when, step) for step in steps),
    ]


def feedback(voices: list[SarvamCallRow]) -> list[RecapFeedback]:
    """About one recap in six did not sound right."""
    return [
        RecapFeedback(
            day=voice.created_at.date(),
            reason=pick.choices(list(REASONS), list(REASONS.values()))[0],
            scope="recent",
            language=voice.language,
            voice="made-up",
            mood="calm",
        )
        for voice in voices
        if pick.random() < 0.17
    ]


def visits(start: datetime, hours: float, guests: int, readers: list[Reader]) -> list[Row]:
    rows: list[Row] = []
    for _ in range(guests):
        reader = Reader(id=uuid4(), token_hash=uuid4().hex)
        readers.append(reader)
        rows.append(request(reader.id, start, "POST /v1/readers", 201, None, 15))
    for reader in pick.sample(readers, k=max(1, len(readers) // 3)):
        when = start + timedelta(hours=pick.uniform(0, hours))
        rows.append(request(reader.id, when, "GET /v1/books", 200, None, 20))
        if pick.random() < 0.8:
            rows.append(request(reader.id, when, "POST /v1/books", 201, None, 40))
        if pick.random() < 0.6:
            rows += [
                request(reader.id, when, RECAP, 201, None, 5200),
                call(reader.id, when, "recap"),
                call(reader.id, when, "voice"),
            ]
        for _ in range(pick.randint(1, 4)):
            when += timedelta(minutes=pick.uniform(1, 15))
            rows += speak(reader.id, when)
            if pick.random() < 0.3:
                rows += check(reader.id, when)
    if pick.random() < 0.3:
        rows.append(request(None, start, "GET /v1/books", 500, "server_error", 30))
    return rows


def checks(now: datetime) -> list[ServerCheck]:
    """Every 5 minutes for the last week, with a short failure and a few deploys."""
    found = []
    for step in range(7 * 24 * 12):
        when = now - timedelta(minutes=5 * step)
        days = step / (24 * 12)
        # At 3 at night, India time, there is a new backup
        since_backup = ((when + timedelta(hours=2.5)).timestamp() / 3600) % 24
        found.append(
            ServerCheck(
                backend_up=not 610 < step < 614,
                app_up=True,
                memory_used=0.16 + pick.uniform(0, 0.03) + (0.12 if 300 < step < 312 else 0),
                disk_used=0.07 - days * 0.002,
                backup_hours=since_backup,
                copy_hours=since_backup,
                backend_version="a1b2c3d" if days < 2 else "9f8e7d6",
                app_version="c4d5e6f" if days < 1 else "b3a2918" if days < 3 else "77aa0c1",
                created_at=when,
            )
        )
    return found


def fill() -> None:
    settings = load_settings()
    own = make_url(settings.sqlalchemy_url)
    server = create_engine(own, poolclass=NullPool, isolation_level="AUTOCOMMIT")
    with server.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {DATABASE} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {DATABASE}"))

    address = own.set(database=DATABASE).render_as_string(hide_password=False)
    os.environ["DATABASE_URL"] = address
    command.upgrade(Config("alembic.ini"), "head")

    engine = create_engine(address, poolclass=NullPool)
    allow_dashboard(engine, settings.dashboard_password.get_secret_value())
    now = datetime.now(UTC)
    readers: list[Reader] = []
    rows: list[Row] = []
    for day in range(DAYS):
        start = now - timedelta(days=DAYS - day)
        rows += visits(start, 23, pick.randint(1, 2 + day // 6), readers)
    # So that "today" is not empty just after midnight
    rows += visits(now - timedelta(minutes=30), 0.2, 2, readers)
    with Session(engine) as session, session.begin():
        session.add_all(readers)
        session.flush()
        past = [row for row in rows if row.created_at < now]
        spoken = [row for row in past if isinstance(row, SarvamCallRow) and row.job == "voice"]
        session.add_all([*past, *feedback(spoken), *checks(now)])
        session.add_all(
            Feedback(
                day=today() - timedelta(days=pick.randint(0, 13)),
                feeling=pick.choices(list(FEELINGS), list(FEELINGS.values()))[0],
                words=pick.choice(WORDS),
            )
            for _ in range(20)
        )
        session.add_all(
            [
                SpeechUse(day=today(), who=EVERYONE, amount=1450),
                RecapUse(day=today(), who=EVERYONE, amount=17),
                PhotoUse(day=today(), who=EVERYONE, amount=6),
            ]
        )


if __name__ == "__main__":
    fill()
