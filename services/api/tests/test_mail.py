"""What we send to Resend, and what we do when it does not work."""

import asyncio
import json
import re
from collections.abc import Callable
from types import SimpleNamespace

import dns.exception
import dns.resolver
import httpx2
import pytest

from app.clients.mail import Mail, MailFailed
from app.services.login_email import _TEXTS, write

SENDER = "Blurt <login@example.com>"


def send(answer: Callable[[httpx2.Request], httpx2.Response], key: str = "a-key") -> None:
    async def run() -> None:
        sender = Mail(key, SENDER, httpx2.MockTransport(answer))
        try:
            await sender.send("asha@example.com", "A subject", "Some words")
        finally:
            await sender.close()

    asyncio.run(run())


def test_what_resend_gets() -> None:
    seen: list[httpx2.Request] = []

    def answer(request: httpx2.Request) -> httpx2.Response:
        seen.append(request)
        return httpx2.Response(200, json={"id": "1"})

    send(answer)

    [request] = seen
    assert (request.method, str(request.url)) == ("POST", "https://api.resend.com/emails")
    assert request.headers["Authorization"] == "Bearer a-key"
    assert request.headers["User-Agent"] == "Blurt"
    assert json.loads(request.content) == {
        "from": SENDER,
        "to": ["asha@example.com"],
        "subject": "A subject",
        "text": "Some words",
    }


@pytest.mark.parametrize("status", [401, 403, 422, 429, 500, 503])
def test_a_refusal_means_nothing_was_sent(status: int) -> None:
    with pytest.raises(MailFailed, match=str(status)) as caught:
        send(lambda _: httpx2.Response(status, json={"message": "asha@example.com is odd"}))

    assert not caught.value.maybe_sent
    assert "asha" not in str(caught.value)


@pytest.mark.parametrize(
    ("error", "maybe_sent"), [(httpx2.ConnectError, False), (httpx2.ReadTimeout, True)]
)
def test_no_answer(error: type[httpx2.RequestError], maybe_sent: bool) -> None:
    def fail(request: httpx2.Request) -> httpx2.Response:
        raise error("asha@example.com", request=request)

    with pytest.raises(MailFailed) as caught:
        send(fail)

    assert caught.value.maybe_sent is maybe_sent
    assert "asha" not in str(caught.value)


def test_without_a_key_nothing_is_sent() -> None:
    with pytest.raises(MailFailed, match="no Resend key") as caught:
        send(lambda _: pytest.fail("It asked Resend"), key="")

    assert not caught.value.maybe_sent


def test_codes_have_six_digits_and_differ() -> None:
    sender = Mail("", SENDER)
    codes = {sender.new_code() for _ in range(200)}
    asyncio.run(sender.close())

    assert all(re.fullmatch(r"[0-9]{6}", code) for code in codes)
    assert len(codes) > 190


@pytest.mark.parametrize(
    ("answer", "receives"),
    [
        (dns.resolver.NXDOMAIN, False),
        # It says that it takes no emails
        ([SimpleNamespace(preference=0, exchange=".")], False),
        ([SimpleNamespace(preference=10, exchange="mail.example.com.")], True),
        (dns.exception.Timeout, True),
    ],
)
def test_can_this_address_receive(
    monkeypatch: pytest.MonkeyPatch, answer: list[object] | type[Exception], receives: bool
) -> None:
    """A domain that does not exist is a typo. If nobody can say, we send it anyway."""

    def resolve(*_: object, **__: object) -> list[object]:
        if isinstance(answer, type):
            raise answer
        return answer

    monkeypatch.setattr(dns.resolver.Resolver, "resolve", resolve)
    sender = Mail("", SENDER)

    async def run() -> bool:
        try:
            return await sender.can_receive("asha@gmial.con")
        finally:
            await sender.close()

    assert asyncio.run(run()) is receives


@pytest.mark.parametrize("language", list(_TEXTS))
def test_the_email_in_every_language(language: str) -> None:
    subject, text = write(language, "012345", 10)  # type: ignore[arg-type]

    assert "012345" in subject
    assert text.count("012345") == 1
    assert "10" in text.replace("012345", "")
    assert "Blurt" in subject and "Blurt" in text
    # Links make an email look like spam, and a code never needs one
    assert "http" not in text and "{" not in subject + text
