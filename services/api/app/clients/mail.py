"""Every email that we send, with Resend: https://resend.com/docs/api-reference/emails/send-email

It keeps each one for 30 days. Nothing here logs who an email is for, or what is in it.
"""

import asyncio
import secrets

import httpx2
from email_validator import EmailNotValidError, validate_email

BASE_URL = "https://api.resend.com"
SECONDS = 10.0
LOOK_UP_SECONDS = 3
# What a laptop takes for every email, because the fake sends none
FAKE_CODE = "123456"


class MailFailed(Exception):
    """Holds only the kind of problem."""

    def __init__(self, problem: str, *, maybe_sent: bool = False) -> None:
        super().__init__(problem)
        self.maybe_sent = maybe_sent


class Mail:
    def __init__(
        self, key: str, sender: str, transport: httpx2.AsyncBaseTransport | None = None
    ) -> None:
        self._key = key
        self._sender = sender
        self._http = httpx2.AsyncClient(
            base_url=BASE_URL,
            # It refuses requests that do not say who they are
            headers={"Authorization": f"Bearer {key}", "User-Agent": "Blurt"},
            timeout=SECONDS,
            transport=transport,
        )

    async def close(self) -> None:
        await self._http.aclose()

    def new_code(self) -> str:
        return f"{secrets.randbelow(1_000_000):06}"

    async def can_receive(self, address: str) -> bool:
        """Whether the part after the "@" takes emails. Yes if we cannot find out now."""
        try:
            await asyncio.to_thread(
                validate_email, address, check_deliverability=True, timeout=LOOK_UP_SECONDS
            )
        except EmailNotValidError:
            return False
        return True

    async def send(self, address: str, subject: str, text: str) -> None:
        if not self._key:
            raise MailFailed("there is no Resend key")
        email = {"from": self._sender, "to": [address], "subject": subject, "text": text}
        try:
            response = await self._http.post("/emails", json=email)
        except httpx2.ConnectError as error:
            raise MailFailed(type(error).__name__) from None
        except httpx2.HTTPError as error:
            # Such as no answer in time
            raise MailFailed(type(error).__name__, maybe_sent=True) from None
        if not response.is_success:
            raise MailFailed(f"status {response.status_code}")


class FakeMail(Mail):
    """For laptops and tests. It sends nothing and asks nobody, so it is free and works offline."""

    def __init__(self) -> None:
        super().__init__("", "")

    def new_code(self) -> str:
        return FAKE_CODE

    async def can_receive(self, address: str) -> bool:
        return True

    async def send(self, address: str, subject: str, text: str) -> None:
        return
