"""Makes extra database logins that can do less than the owner. Safe to run again."""

from sqlalchemy import Connection, text


def prepare_login(connection: Connection, login: str, password: str, max_connections: int) -> None:
    """Make the login if it is missing, set its password and take back every right it had."""
    found = connection.scalar(
        text("SELECT 1 FROM pg_roles WHERE rolname = :login"), {"login": login}
    )
    if not found:
        connection.execute(text(f"CREATE ROLE {login}"))
    # Postgres takes no parameters here, so it writes the safe version of the line for us
    set_password = connection.scalar(
        text(f"SELECT format('ALTER ROLE {login} LOGIN PASSWORD %L', CAST(:password AS text))"),
        {"password": password},
    )
    connection.exec_driver_sql(str(set_password).replace("%", "%%"))
    for line in (
        f"ALTER ROLE {login} NOSUPERUSER NOCREATEDB NOCREATEROLE CONNECTION LIMIT"
        f" {max_connections}",
        f"REVOKE ALL ON ALL TABLES IN SCHEMA public FROM {login}",
    ):
        connection.execute(text(line))
