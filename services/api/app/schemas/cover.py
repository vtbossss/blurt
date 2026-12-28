"""The address of a cover. We save Open Library's, and show our own copy if we keep them."""

import re
from typing import Annotated

from pydantic import BeforeValidator, PlainSerializer, StringConstraints

from app.clients.open_library import COVER_URL
from app.core.settings import load_settings

THEIRS = re.compile(r"^https://covers\.openlibrary\.org/b/id/([0-9]{1,12})-M\.jpg$")
# Where phones reach our copies. Empty means that we keep none
OURS = load_settings().covers_url.rstrip("/")


def number_in(url: str | None) -> int | None:
    found = THEIRS.match(url or "")
    return int(found[1]) if found else None


def to_ours(url: str | None) -> str | None:
    number = number_in(url)
    return url if number is None or not OURS else f"{OURS}/{number}.jpg"


def to_theirs(url: object) -> object:
    """The app sends back what it got from a search. The rest is checked afterwards."""
    if OURS and isinstance(url, str) and url.startswith(f"{OURS}/"):
        name = url.removeprefix(f"{OURS}/")
        if re.fullmatch(r"[0-9]{1,12}\.jpg", name):
            return COVER_URL.format(name.removesuffix(".jpg"))
    return url


CoverShown = Annotated[str | None, PlainSerializer(to_ours, return_type=str | None)]
# Exactly what a search gives. The app shows covers by itself, so no other address may get in
CoverUrl = Annotated[str, BeforeValidator(to_theirs), StringConstraints(pattern=THEIRS.pattern)]
