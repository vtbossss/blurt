import asyncio
import json
import re
from collections.abc import Iterator
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import Engine, NullPool, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.core.settings import Settings, load_settings
from app.dashboard_login import allow_dashboard
from app.main import app
from app.repositories import daily_use
from app.repositories.database import create_engine as async_engine
from app.repositories.database import create_sessions
from app.repositories.tables import PhotoUse, RecapUse, SpeechUse
from app.services.limits import EVERYONE, today

pytestmark = pytest.mark.usefixtures("tables")

PASSWORD = "it's 100% made: up"
OPEN = {"requests", "sarvam_calls", "recap_feedback", "feedback", "server_checks"}
PANELS = [
    panel
    for panel in json.loads(Path("dashboard/blurt.json").read_text())["panels"]
    if "targets" in panel
]


@pytest.fixture
def owner() -> Iterator[Engine]:
    engine = create_engine(load_settings().sqlalchemy_url, poolclass=NullPool)
    yield engine
    engine.dispose()


def login(owner: Engine, password: str = PASSWORD) -> Engine:
    address = make_url(owner.url).set(username="dashboard", password=password)
    return create_engine(address, poolclass=NullPool)


@pytest.fixture
def dashboard(owner: Engine) -> Engine:
    allow_dashboard(owner, PASSWORD)
    return login(owner)


def test_it_can_read_only_the_usage_rows(owner: Engine, dashboard: Engine) -> None:
    """If this fails, the dashboard can open something private, such as a journal."""
    # Asks the database itself, so tables we add later are checked too
    tables = set(inspect(owner).get_table_names())
    assert tables > OPEN
    readable = set()
    for table in tables:
        with dashboard.connect() as connection:
            try:
                connection.execute(text(f"SELECT * FROM {table} LIMIT 1"))
                readable.add(table)
            except ProgrammingError as error:
                assert "permission denied" in str(error)

    assert readable == OPEN


def pool(dashboard: Engine) -> tuple[float, float, float]:
    with dashboard.connect() as connection:
        [row] = connection.execute(text("SELECT * FROM todays_pool()")).all()
        return row.speech_seconds, row.recaps, row.photos


def test_todays_pool_is_for_everyone_together_and_starts_again_after_a_reset(
    owner: Engine, dashboard: Engine
) -> None:
    """The dashboard once counted the calls since midnight, so a reset did not show."""

    async def use_or_reset(*, reset: bool) -> None:
        engine = async_engine(load_settings().sqlalchemy_url)
        sessions = create_sessions(engine)
        if reset:
            await daily_use.reset(sessions, today())
        else:
            yesterday = today() - timedelta(days=1)
            for day, amount in ((yesterday, 900), (today(), 90)):
                limits = {str(uuid4()): 1000, "address made-up": 1000, EVERYONE: 1000}
                await daily_use.add(sessions, SpeechUse, day, amount, limits)
            await daily_use.add(sessions, RecapUse, today(), 1, {EVERYONE: 50})
            await daily_use.add(sessions, PhotoUse, today(), 2, {EVERYONE: 50})
        await engine.dispose()

    asyncio.run(use_or_reset(reset=True))
    assert pool(dashboard) == (0, 0, 0)

    asyncio.run(use_or_reset(reset=False))
    assert pool(dashboard) == (90, 1, 2)

    asyncio.run(use_or_reset(reset=True))
    assert pool(dashboard) == (0, 0, 0)


def test_nobody_else_can_ask_for_todays_pool(owner: Engine, dashboard: Engine) -> None:
    with owner.connect() as connection:
        allowed = connection.scalars(
            text(
                "SELECT grantee FROM information_schema.routine_privileges"
                " WHERE routine_name = 'todays_pool' AND grantee <> grantor"
            )
        ).all()

    assert allowed == ["dashboard"]


@pytest.mark.parametrize(
    "change",
    ["DELETE FROM requests", "CREATE TABLE notes (id int)", "ALTER ROLE dashboard SUPERUSER"],
)
def test_it_cannot_change_anything(dashboard: Engine, change: str) -> None:
    with dashboard.connect() as connection:
        # Even if someone turns off the read-only setting first
        connection.execute(text("SET default_transaction_read_only = off"))
        connection.commit()
        with pytest.raises(ProgrammingError, match=r"permission denied|must be owner"):
            connection.execute(text(change))


def test_running_it_again_changes_the_password_and_takes_back_extra_rights(owner: Engine) -> None:
    allow_dashboard(owner, "old")
    with owner.begin() as connection:
        connection.execute(text("GRANT SELECT ON readers TO dashboard"))

    allow_dashboard(owner, PASSWORD)

    with pytest.raises(OperationalError):
        login(owner, "old").connect()
    with (
        login(owner).connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("SELECT * FROM readers"))


def test_an_empty_password_is_refused(owner: Engine) -> None:
    with pytest.raises(RuntimeError, match="make dashboard"):
        allow_dashboard(owner, "")


@pytest.mark.parametrize("panel", PANELS, ids=lambda panel: panel["title"])
def test_every_chart_can_ask_its_question(dashboard: Engine, panel: dict[str, object]) -> None:
    """Fails if someone renames a column and forgets the dashboard."""
    targets = panel["targets"]
    assert isinstance(targets, list)
    [target] = targets
    # Fill in what Grafana fills in
    query = re.sub(r"\$__timeFilter\((\w+)\)", r"\1 > now() - interval '7 days'", target["rawSql"])
    query = re.sub(r"\$__timeFrom\(\)", "(now() - interval '7 days')", query)
    query = query.replace("$__timeTo()", "now()")
    query = query.replace("$credits_on", "2026-12-27 19:30+05:30")
    query = query.replace("$request", "%")
    limits = "recaps_a_day|minutes_a_day|photos_a_day"
    query = re.sub(rf"\$(rupees_\w+|credits_were|{limits})", "1", query)
    assert "$" not in query

    with dashboard.connect() as connection:
        connection.exec_driver_sql(query.replace("%", "%%"))


def test_the_limits_on_the_dashboard_are_the_real_ones() -> None:
    """If this fails, someone changed a daily limit and the dashboard still shows the old one."""
    variables = {
        variable["name"]: variable["query"]
        for variable in json.loads(Path("dashboard/blurt.json").read_text())["templating"]["list"]
    }
    fields = Settings.model_fields

    assert int(variables["recaps_a_day"]) == fields["daily_recaps"].default
    assert int(variables["photos_a_day"]) == fields["daily_photos"].default
    assert int(variables["minutes_a_day"]) * 60 == fields["daily_speech_seconds"].default


def test_the_charts_name_real_endpoints() -> None:
    """A chart that waits for a renamed endpoint would show 0 and look fine."""
    queries = " ".join(panel["targets"][0]["rawSql"] for panel in PANELS)
    named = set(re.findall(r"'((?:GET|POST|PATCH|DELETE) /v1/[^']*)'", queries))
    real = {
        f"{method.upper()} {path}"
        for path, methods in app.openapi()["paths"].items()
        for method in methods
    }

    assert named
    assert named <= real
