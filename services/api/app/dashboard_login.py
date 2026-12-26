"""Gives our private dashboard its own database login. It can read the usage rows, and no more.

Run it with `make dashboard`. It is safe to run again.
"""

from sqlalchemy import Engine, NullPool, create_engine, text

from app.core.settings import load_settings
from app.repositories.tables import RequestRow, SarvamCallRow

LOGIN = "dashboard"
TABLES = f"{RequestRow.__tablename__}, {SarvamCallRow.__tablename__}"


def allow_dashboard(engine: Engine, password: str) -> None:
    if not password:
        raise RuntimeError("DASHBOARD_PASSWORD is empty. Run: make dashboard")
    with engine.begin() as connection:
        found = connection.scalar(
            text("SELECT 1 FROM pg_roles WHERE rolname = :login"), {"login": LOGIN}
        )
        if not found:
            connection.execute(text(f"CREATE ROLE {LOGIN}"))
        # Postgres takes no parameters here, so it writes the safe version of the line for us
        set_password = connection.scalar(
            text(f"SELECT format('ALTER ROLE {LOGIN} LOGIN PASSWORD %L', CAST(:password AS text))"),
            {"password": password},
        )
        connection.exec_driver_sql(str(set_password).replace("%", "%%"))
        for line in (
            f"ALTER ROLE {LOGIN} NOSUPERUSER NOCREATEDB NOCREATEROLE CONNECTION LIMIT 10",
            f"ALTER ROLE {LOGIN} SET default_transaction_read_only = on",
            # A slow chart must not slow down readers
            f"ALTER ROLE {LOGIN} SET statement_timeout = '10s'",
            f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {LOGIN}",
            f"GRANT SELECT ON {TABLES} TO {LOGIN}",
        ):
            connection.execute(text(line))


if __name__ == "__main__":
    settings = load_settings()
    allow_dashboard(
        create_engine(settings.sqlalchemy_url, poolclass=NullPool),
        settings.dashboard_password.get_secret_value(),
    )
