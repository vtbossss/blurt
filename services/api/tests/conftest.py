import pytest
from alembic import command
from alembic.config import Config


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config("alembic.ini")


@pytest.fixture(scope="session")
def tables(alembic_config: Config) -> None:
    """Build the test database with the real migrations."""
    command.upgrade(alembic_config, "head")
