import pytest
from alembic import command
from alembic.config import Config

pytestmark = pytest.mark.usefixtures("tables")


def test_the_migrations_build_the_tables_in_the_code(alembic_config: Config) -> None:
    command.check(alembic_config)


def test_the_migrations_can_be_undone_and_run_again(alembic_config: Config) -> None:
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
