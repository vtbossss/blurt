"""Settings, read from environment variables. Nothing else in the app reads them."""

from typing import Literal

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings

# "speech" is normal. The others let us see what the app does when something goes wrong
type FakeAnswer = Literal[
    "speech", "silence", "busy", "slow", "unreachable", "no_credits", "no_takeaways"
]


class Settings(BaseSettings):
    database_url: str
    # Hidden if it is ever printed. Empty until someone adds it with `make config`
    sarvam_api_key: SecretStr = SecretStr("")
    # Another account's key, for when the first one cannot pay. Empty means that there is none
    sarvam_backup_key: SecretStr = SecretStr("")
    # Laptops use the fake. The live server must never put made-up words in a journal
    sarvam_mode: Literal["fake", "real"] = "real"
    fake_sarvam: FakeAnswer = "speech"
    # Web addresses that may call us from a browser, with commas between. None by default
    web_origins: str = ""
    # The page at /docs that lists every endpoint. Only for laptops: on the live server, it would
    # invite strangers to use up our limits
    show_docs: bool = False
    # For the dashboard's own database login. The backend itself never uses it
    dashboard_password: SecretStr = SecretStr("")
    # The same for the live backend's login, which `make deploy` sets up
    api_db_password: SecretStr = SecretStr("")
    # Agreed in docs/api-contract.md. The app stops recording at the same time
    max_recording_seconds: int = Field(default=180, gt=0)
    # Protect our Sarvam credits. The fake is free, so these do not count it. 0 turns
    # speech off
    daily_speech_seconds_per_reader: int = Field(default=10 * 60, ge=0)
    # One person can start many guests, so this keeps them from using up the day for everyone.
    # People on one Wi-Fi or mobile network can share an address, so it is more than one reader's
    daily_speech_seconds_per_address: int = Field(default=25 * 60, ge=0)
    daily_speech_seconds: int = Field(default=1000 * 60, ge=0)
    # Even a word makes us write takeaways, which costs too. So a short recording counts as this
    # much, and nobody can send thousands of them in a day
    min_counted_speech_seconds: int = Field(default=10, ge=0)
    # New recaps. Each costs up to about ₹1.50. 0 turns new ones off, and saved ones still play
    daily_recaps_per_reader: int = Field(default=10, ge=0)
    daily_recaps_per_address: int = Field(default=20, ge=0)
    daily_recaps: int = Field(default=1000, ge=0)
    # Photos of a page. Each costs about ₹0.50, more than anything but a recap. 0 turns them off
    daily_photos_per_reader: int = Field(default=3, ge=0)
    daily_photos_per_address: int = Field(default=10, ge=0)
    daily_photos: int = Field(default=50, ge=0)
    # Books that get a list of ideas by themselves, after someone checked one without a list. Each
    # costs about ₹0.03, only once. 0 turns it off
    daily_idea_lists: int = Field(default=20, ge=0)
    # Entries closer together than this belong to one reading session, for the recap
    session_gap_hours: float = Field(default=3, gt=0)
    # High, because many phones on mobile data can share one address
    daily_guests_per_address: int = Field(default=100, ge=0)
    # So nobody can make Blurt slow for everyone. Far more than people need, even when many of them
    # share one address
    requests_per_minute_per_address: int = Field(default=600, gt=0)
    recordings_per_minute_per_address: int = Field(default=30, gt=0)
    recordings_at_once_per_address: int = Field(default=10, gt=0)

    # Login with an email and a code. Off, unless a place switches it on, like `blurts_open`
    login_open: bool = False
    # Laptops use the fake, which sends nothing. Its code is always the same
    mail_mode: Literal["fake", "real"] = "real"
    # Hidden if it is ever printed. Empty until someone adds it with `make server-setup`
    resend_api_key: SecretStr = SecretStr("")
    mail_from: str = "Blurt <login@blurt.vtbossss.com>"
    # Resend's free plan sends 100 emails a day, and 3,000 a month. With 90, we never reach either
    daily_codes: int = Field(default=90, ge=0)
    daily_codes_per_email: int = Field(default=5, ge=0)
    daily_codes_per_device: int = Field(default=5, ge=0)
    daily_codes_per_address: int = Field(default=10, ge=0)
    seconds_between_codes: int = Field(default=60, ge=0)

    # Where we keep copies of covers, and where phones reach them. Empty means that phones get them
    # from Open Library, which is much slower
    covers_folder: str = ""
    covers_url: str = ""

    # Open Library allows three searches a second instead of one if it can write to us. Only it sees
    # this. Empty means that we do not say
    open_library_email: str = Field(
        default="", pattern=r"^([A-Za-z0-9._+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+)?$"
    )
    # How often we get the popular books from Open Library again, for our own list. 0 never does.
    # Not often, because it asks apps not to fetch a lot at once. Searches add new books anyway
    book_list_refresh_days: int = Field(default=30, ge=0)

    # The window with everyone's blurts. Off, unless a place switches it on: laptops in the top
    # compose.yaml, and the live server in deploy/compose.yaml
    blurts_open: bool = False

    @property
    def sqlalchemy_url(self) -> str:
        """Same address, with the driver we use added to it."""
        _, _, rest = self.database_url.partition("://")
        return f"postgresql+psycopg://{rest}"

    @property
    def allowed_origins(self) -> list[str]:
        # Browsers never send a slash at the end, so an address with one would never match
        origins = (origin.strip().rstrip("/") for origin in self.web_origins.split(","))
        return [origin for origin in origins if origin]


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        # Name the settings only. Never show their values.
        names = ", ".join(str(item["loc"][0]).upper() for item in error.errors())
        raise RuntimeError(f"Missing or wrong settings: {names}. Run: make config-check") from None
