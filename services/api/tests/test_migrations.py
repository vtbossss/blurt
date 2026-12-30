from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app.core.settings import load_settings
from app.repositories.tables import Reader, RequestRow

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
