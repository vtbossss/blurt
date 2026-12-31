"""Gets one cover from Open Library.

Its rules are at https://openlibrary.org/dev/docs/api/covers. We may show covers, but never collect
them in advance. So ask only for one that somebody is about to see.
"""

from collections.abc import Sequence

import httpx2

from app.clients.open_library import COVER_URL, HEADERS, STAY_CONNECTED_SECONDS

# It sends us on to the Internet Archive, which keeps the pictures. Nowhere else
HOSTS = ("openlibrary.org", "archive.org")
MAX_HOPS = 5
# They are about 20 KB
MAX_BYTES = 500_000
JPEG = b"\xff\xd8\xff"
TIMEOUT = httpx2.Timeout(15, connect=5)


class CoverFailed(Exception):
    """No picture this time. Holds only the kind of problem."""


class CoverClient:
    def __init__(self, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        # Each picture comes through three servers, and connecting takes longer than the answer
        self._http = httpx2.AsyncClient(
            headers=HEADERS,
            timeout=TIMEOUT,
            limits=httpx2.Limits(keepalive_expiry=STAY_CONNECTED_SECONDS),
            transport=transport,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def get(self, number: int) -> bytes:
        """The picture, as a JPEG."""
        # Without this, it sends an empty picture for a cover that it does not have
        url = httpx2.URL(COVER_URL.format(number), params={"default": "false"})
        try:
            for _ in range(MAX_HOPS):
                if url.scheme != "https" or not _is_one_of(url.host, HOSTS):
                    raise CoverFailed("sent to another place")
                async with self._http.stream("GET", url) as response:
                    if response.has_redirect_location:
                        url = url.join(response.headers["Location"])
                        continue
                    if response.status_code != 200:
                        raise CoverFailed(f"status {response.status_code}")
                    return await _read(response)
        except (httpx2.HTTPError, httpx2.InvalidURL) as error:
            raise CoverFailed(type(error).__name__) from None
        raise CoverFailed("sent around in circles")


async def _read(response: httpx2.Response) -> bytes:
    picture = b""
    async for part in response.aiter_bytes():
        picture += part
        if len(picture) > MAX_BYTES:
            raise CoverFailed("too large")
    if not picture.startswith(JPEG):
        raise CoverFailed("not a JPEG")
    return picture


def _is_one_of(host: str, names: Sequence[str]) -> bool:
    return any(host == name or host.endswith(f".{name}") for name in names)
