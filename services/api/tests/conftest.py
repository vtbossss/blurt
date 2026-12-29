import pytest
from alembic import command
from alembic.config import Config

from app.services import story


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config("alembic.ini")


@pytest.fixture(scope="session")
def tables(alembic_config: Config) -> None:
    """Build the test database with the real migrations."""
    command.upgrade(alembic_config, "head")


@pytest.fixture(autouse=True)
def no_maps(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    """Many tests are about Godan and count what we ask. With its map, we would ask more."""
    if request.module.__name__ != "tests.test_story":
        monkeypatch.setattr(story, "MAPS", {})
