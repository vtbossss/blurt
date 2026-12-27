import json
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import Engine, NullPool, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.core.settings import load_settings
from app.dashboard_login import allow_dashboard

pytestmark = pytest.mark.usefixtures("tables")

PASSWORD = "it's 100% made: up"
OPEN = {"requests", "sarvam_calls", "recap_feedback"}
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
    query = re.sub(r"\$__timeFrom\(\)", "now() - interval '7 days'", query)
    query = re.sub(r"\$rupees_\w+", "1", query)
    assert "$" not in query

    with dashboard.connect() as connection:
        connection.exec_driver_sql(query.replace("%", "%%"))
