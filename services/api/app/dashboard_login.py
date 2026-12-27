"""Gives our private dashboard its own database login. It can read the usage rows and what
people thought of their recaps, and no more.

Run it with `make dashboard`. It is safe to run again.
"""

from sqlalchemy import Engine, NullPool, create_engine, text

from app.core.settings import load_settings
from app.database_login import prepare_login
from app.repositories.tables import RecapFeedback, RequestRow, SarvamCallRow

LOGIN = "dashboard"
MAX_CONNECTIONS = 10
TABLES = ", ".join(table.__tablename__ for table in (RequestRow, SarvamCallRow, RecapFeedback))


def allow_dashboard(engine: Engine, password: str) -> None:
    if not password:
        raise RuntimeError("DASHBOARD_PASSWORD is empty. Run: make dashboard")
    with engine.begin() as connection:
        prepare_login(connection, LOGIN, password, MAX_CONNECTIONS)
        for line in (
            f"ALTER ROLE {LOGIN} SET default_transaction_read_only = on",
            # A slow chart must not slow down readers
            f"ALTER ROLE {LOGIN} SET statement_timeout = '10s'",
            f"GRANT SELECT ON {TABLES} TO {LOGIN}",
        ):
            connection.execute(text(line))


if __name__ == "__main__":
    settings = load_settings()
    allow_dashboard(
        create_engine(settings.sqlalchemy_url, poolclass=NullPool),
        settings.dashboard_password.get_secret_value(),
    )
