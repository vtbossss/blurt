from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.settings import load_settings
from app.main import app
from app.repositories.tables import Reader, RequestRow
from app.services.readers import hash_secret

pytestmark = pytest.mark.usefixtures("tables")


def test_the_migrations_build_the_tables_in_the_code(alembic_config: Config) -> None:
    command.check(alembic_config)


def test_the_migrations_can_be_undone_and_run_again(alembic_config: Config) -> None:
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")


def test_only_the_rows_of_our_own_tests_are_forgotten(alembic_config: Config) -> None:
    """This runs once on the live server, and what it deletes is gone."""
    tester, reader = uuid4(), uuid4()
    run = datetime(2026, 12, 28, 12, 0, tzinfo=UTC)
    rows: list[tuple[UUID | None, str, int, str | None, float]] = [
        # A run of `make api-try`. Only the guest for the books does not delete itself
        (None, "POST /v1/readers", 201, None, -1),
        (None, "PATCH /v1/me", 422, "invalid_input", 0),
        (None, "DELETE /v1/me", 204, None, 6),
        (tester, "POST /v1/readers", 201, None, -1),
        (tester, "GET /v1/books/search", 422, "invalid_input", 2),
        (tester, "POST /v1/books", 201, None, 40),
        # Someone who used Blurt at the same moment, and got an error too
        (reader, "POST /v1/books", 201, None, 1),
        (reader, "POST /v1/books/{book_id}/entries", 422, "invalid_input", 3),
        # Someone who deleted their data a little later
        (None, "DELETE /v1/me", 204, None, 60),
    ]
    command.downgrade(alembic_config, "a94c0d7be215")
    engine = create_engine(load_settings().sqlalchemy_url)
    with Session(engine) as session, session.begin():
        session.execute(text("DELETE FROM requests"))
        session.add_all(Reader(id=who, token_hash=who.hex) for who in (tester, reader))
        session.flush()
        session.add_all(
            RequestRow(
                reader_id=who,
                endpoint=endpoint,
                status=status,
                error_code=error,
                milliseconds=1,
                created_at=run + timedelta(seconds=seconds),
            )
            for who, endpoint, status, error, seconds in rows
        )

    command.upgrade(alembic_config, "head")

    with Session(engine) as session, session.begin():
        left = session.scalars(select(RequestRow).order_by(RequestRow.created_at)).all()
        assert [(row.reader_id, row.endpoint) for row in left] == [
            (who, endpoint) for who, endpoint, *_ in rows[-3:]
        ]
        session.execute(text("DELETE FROM requests"))
    engine.dispose()


def test_only_recaps_that_can_say_last_time_in_the_middle_are_forgotten(
    alembic_config: Config,
) -> None:
    command.downgrade(alembic_config, "b26f9d4e7c03")
    engine = create_engine(load_settings().sqlalchemy_url)
    reader, once, twice = uuid4(), uuid4(), uuid4()
    with engine.begin() as connection:

        def add(table: str, **values: object) -> None:
            names, places = ", ".join(values), ", ".join(f":{name}" for name in values)
            connection.execute(text(f"INSERT INTO {table} ({names}) VALUES ({places})"), values)

        add("readers", id=reader, token_hash=reader.hex)
        for book, entries in ((once, 1), (twice, 2)):
            add("books", id=book, reader_id=reader, title="A", author="B", same_book=book.hex)
            for _ in range(entries):
                entry = uuid4()
                words = {"transcript": "a", "transcript_shown": "a", "takeaways": "[]"}
                names = {"client_id": entry.hex, "chapter": "", "mood": "sad"}
                add("entries", id=entry, book_id=book, **words, **names)
            words = {"language": "en-IN", "text_spoken": "a", "text_shown": "a", "voice": "v"}
            sound = {"audio": b"a", "seconds": 1, "newest_entry_id": entry}
            add("recaps", id=uuid4(), book_id=book, scope="recent", **words, **sound)

    command.upgrade(alembic_config, "head")

    with engine.begin() as connection:
        assert connection.scalars(text("SELECT book_id FROM recaps")).all() == [once]
        assert not any(connection.scalars(text("SELECT new_session FROM entries")))
        connection.execute(text("DELETE FROM readers WHERE id = :id"), {"id": reader})
    engine.dispose()


def test_everyone_keeps_their_journal_when_tokens_move(alembic_config: Config) -> None:
    """The token stays the same on their phone, and must still open the same journal."""
    command.downgrade(alembic_config, "e4a17c60d92b")
    engine = create_engine(load_settings().sqlalchemy_url)

    def start(token: str) -> None:
        """What the version before this one does for a new guest who adds a book."""
        reader = uuid4()
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO readers (id, token_hash) VALUES (:id, :token_hash)"),
                {"id": reader, "token_hash": hash_secret(token)},
            )
            connection.execute(
                text(
                    "INSERT INTO books (id, reader_id, title, author, same_book)"
                    " VALUES (:id, :reader, :title, 'Someone', 'same')"
                ),
                {"id": uuid4(), "reader": reader, "title": f"The book of {token}"},
            )

    def count(table: str) -> int:
        with engine.connect() as connection:
            return int(connection.scalar(text(f"SELECT count(*) FROM {table}")) or 0)

    people = ["asha", "ravi"]
    for token in people:
        start(token)

    command.upgrade(alembic_config, "c7d31f0a8e54")
    # The old version still runs for a few seconds. It knows nothing about the new table
    start("late")
    command.upgrade(alembic_config, "head")

    assert count("tokens") == count("readers")
    # Only one place says who can come in, or someone could not log out
    assert count("readers WHERE token_hash IS NOT NULL") == 0
    with TestClient(app) as client:
        for token in [*people, "late"]:
            me = {"Authorization": f"Bearer {token}"}
            [book] = client.get("/v1/books", headers=me).json()
            assert book["title"] == f"The book of {token}"
            assert client.delete("/v1/me", headers=me).status_code == 204

    # Going back loses nobody, and lets nobody in who logged out everywhere
    with TestClient(app) as client:
        new = client.post("/v1/readers").json()
        gone = client.post("/v1/readers").json()
    with engine.begin() as connection:
        connection.execute(
            text("DELETE FROM tokens WHERE reader_id = :id"), {"id": gone["reader_id"]}
        )
    command.downgrade(alembic_config, "e4a17c60d92b")
    with engine.connect() as connection:
        saved = connection.scalar(
            text("SELECT token_hash FROM readers WHERE id = :id"), {"id": new["reader_id"]}
        )
    assert saved == hash_secret(new["token"])
    command.upgrade(alembic_config, "head")
    with TestClient(app) as client:
        for person, status in ((new, 200), (gone, 401)):
            me = {"Authorization": f"Bearer {person['token']}"}
            assert client.get("/v1/me", headers=me).status_code == status
    engine.dispose()


def test_recaps_stay_when_sessions_get_their_own(alembic_config: Config) -> None:
    command.downgrade(alembic_config, "5d9e2b71c4f6")
    engine = create_engine(load_settings().sqlalchemy_url)
    reader, book = uuid4(), uuid4()
    add = text(
        "INSERT INTO recaps (id, book_id, scope, language, text_spoken, text_shown, audio,"
        " seconds, newest_entry_id) VALUES (:id, :book, :scope, 'en-IN', '', '', '', 1, :id)"
    )
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO readers (id, token_hash) VALUES (:id, :hash)"),
            {"id": reader, "hash": reader.hex},
        )
        connection.execute(
            text(
                "INSERT INTO books (id, reader_id, title, author, same_book)"
                " VALUES (:id, :reader, 'Emma', '', 'emma')"
            ),
            {"id": book, "reader": reader},
        )
        for scope in ("recent", "whole_book"):
            connection.execute(add, {"id": uuid4(), "book": book, "scope": scope})

    command.upgrade(alembic_config, "head")

    with engine.begin() as connection:
        kept = "SELECT scope FROM recaps WHERE book_id = :book ORDER BY scope"
        assert connection.scalars(text(kept), {"book": book}).all() == ["recent", "whole_book"]
    # Still only one of each, also for a version of the backend that does not know the new column
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(add, {"id": uuid4(), "book": book, "scope": "recent"})
    with engine.begin() as connection:
        connection.execute(text("DELETE FROM readers WHERE id = :id"), {"id": reader})
    engine.dispose()
