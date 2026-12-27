"""Gives the live backend its own database login. It can use the rows, but not change the tables.

The owner's login is only for database updates and backups. `make deploy` runs this after every
update, so it covers new tables too.
"""

from sqlalchemy import Engine, NullPool, create_engine, text

from app.core.settings import load_settings
from app.database_login import prepare_login
from app.repositories.tables import Base

LOGIN = "blurt_api"
# The backend opens up to 15 at once. During an update, two versions can run together
MAX_CONNECTIONS = 40


def allow_api(engine: Engine, password: str) -> None:
    if not password:
        raise RuntimeError("API_DB_PASSWORD is empty. Run: make server-setup")
    with engine.begin() as connection:
        prepare_login(connection, LOGIN, password, MAX_CONNECTIONS)
        tables = ", ".join(Base.metadata.tables)
        connection.execute(text(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {tables} TO {LOGIN}"))


if __name__ == "__main__":
    settings = load_settings()
    allow_api(
        create_engine(settings.sqlalchemy_url, poolclass=NullPool),
        settings.api_db_password.get_secret_value(),
    )
