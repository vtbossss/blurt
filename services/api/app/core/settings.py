"""Settings, read from environment variables. Nothing else in the app reads them."""

from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    # Hidden if it is ever printed. Empty until someone adds it with `make config`
    sarvam_api_key: SecretStr = SecretStr("")

    @property
    def sqlalchemy_url(self) -> str:
        """Same address, with the driver we use added to it."""
        _, _, rest = self.database_url.partition("://")
        return f"postgresql+psycopg://{rest}"


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        # Name the settings only. Never show their values.
        names = ", ".join(str(item["loc"][0]).upper() for item in error.errors())
        raise RuntimeError(f"Missing or wrong settings: {names}. Run: make config-check") from None
