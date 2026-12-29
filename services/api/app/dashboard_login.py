"""Gives our private dashboard its own database login. It can read the usage rows, today's totals
for the daily limits, what people told us about Blurt and their recaps, and how the server is
doing, and no more.

`make dashboard` runs it on a laptop, and each deploy on the server. It is safe to run again.
"""

from sqlalchemy import Engine, NullPool, create_engine, text

from app.core.settings import load_settings
from app.database_login import prepare_login
from app.repositories.tables import (
    Feedback,
    RecapFeedback,
    RequestRow,
    SarvamCallRow,
    ServerCheck,
)

LOGIN = "dashboard"
MAX_CONNECTIONS = 10
TABLES = ", ".join(
    table.__tablename__
    for table in (RequestRow, SarvamCallRow, RecapFeedback, Feedback, ServerCheck)
)
# What everyone together used today, from the same counts as the daily limits. So it starts again
# when someone resets them. The dashboard cannot open those tables, because they have readers' IDs
TODAYS_POOL = """
CREATE FUNCTION todays_pool() RETURNS TABLE (speech_seconds float, recaps float, photos float)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public, pg_temp AS $$
  WITH today AS (SELECT (now() AT TIME ZONE 'Asia/Kolkata')::date AS day)
  SELECT
    COALESCE((SELECT seconds FROM speech_use JOIN today USING (day) WHERE who = 'everyone'), 0),
    COALESCE((SELECT recaps FROM recap_use JOIN today USING (day) WHERE who = 'everyone'), 0),
    COALESCE((SELECT photos FROM photo_use JOIN today USING (day) WHERE who = 'everyone'), 0)
$$
"""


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
            "DROP FUNCTION IF EXISTS todays_pool()",
            TODAYS_POOL,
            "REVOKE ALL ON FUNCTION todays_pool() FROM PUBLIC",
            f"GRANT EXECUTE ON FUNCTION todays_pool() TO {LOGIN}",
        ):
            connection.execute(text(line))


if __name__ == "__main__":
    settings = load_settings()
    allow_dashboard(
        create_engine(settings.sqlalchemy_url, poolclass=NullPool),
        settings.dashboard_password.get_secret_value(),
    )
