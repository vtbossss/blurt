"""Login with an email and a code. The rules are in docs/api-contract.md, under "Login"."""

from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from time import monotonic
from uuid import uuid4

import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.clients.mail import FakeMail, MailFailed
from app.core.settings import load_settings
from app.main import app
from app.repositories import logins as login_rows
from app.repositories.tables import Base
from app.services import limits, logins
from app.services.limits import CodeLimits

pytestmark = pytest.mark.usefixtures("tables")

LOGIN = "/v1/me/login"
CODE = "123456"

type Headers = dict[str, str]


class Outbox(FakeMail):
    """Keeps what we would send, and can fail."""

    def __init__(self) -> None:
        super().__init__()
        self.sent: list[tuple[str, str, str]] = []
        self.problem: MailFailed | None = None
        self.receives = True

    async def can_receive(self, address: str) -> bool:
        return self.receives

    async def send(self, address: str, subject: str, text: str) -> None:
        if self.problem:
            raise self.problem
        self.sent.append((address, subject, text))


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        set_limits()
        yield test_client


@pytest.fixture
def outbox(client: TestClient) -> Outbox:
    outbox = app.state.mail = Outbox()
    return outbox


def set_limits(
    *,
    email: int = 1000,
    device: int = 1000,
    address: int = 1000,
    everyone: int = 1000,
    wait: int = 0,
) -> None:
    app.state.code_limits = CodeLimits(
        each_email=email,
        each_device=device,
        each_address=address,
        everyone=everyone,
        seconds_between=wait,
    )


def device(client: TestClient) -> Headers:
    token = client.post("/v1/readers").json()["token"]
    return {"Authorization": f"Bearer {token}"}


def someone() -> str:
    return f"asha.{uuid4().hex[:12]}@example.com"


def ask(client: TestClient, who: Headers, email: str, **more: str) -> httpx2.Response:
    return client.post(f"{LOGIN}/code", headers=who, json={"email": email} | more)


def enter(client: TestClient, who: Headers, email: str, code: str = CODE) -> httpx2.Response:
    return client.post(LOGIN, headers=who, json={"email": email, "code": code})


def log_in(client: TestClient, who: Headers, email: str) -> dict[str, object]:
    assert ask(client, who, email).status_code == 204
    response = enter(client, who, email)
    assert response.status_code == 200, response.text
    answer: dict[str, object] = response.json()
    return answer


def add_book(client: TestClient, who: Headers, title: str = "Godan") -> str:
    book = client.post("/v1/books", headers=who, json={"title": title, "author": "Someone"})
    return str(book.json()["id"])


def titles(client: TestClient, who: Headers) -> list[str]:
    return [book["title"] for book in client.get("/v1/books", headers=who).json()]


def problem(response: httpx2.Response) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


WRONG = (422, "code_wrong")


def test_a_guest_adds_an_email_and_keeps_everything(client: TestClient) -> None:
    phone, email = device(client), someone()
    add_book(client, phone)
    assert client.get(LOGIN, headers=phone).json() == {"email": None}

    answer = log_in(client, phone, email)

    short = "as…@example.com"
    assert answer == {"email": short, "joined": False, "moved_books": [], "needs_yes": None}
    assert client.get(LOGIN, headers=phone).json() == {"email": short}
    assert titles(client, phone) == ["Godan"]


def test_the_same_journal_opens_on_another_device(client: TestClient) -> None:
    phone, laptop, email = device(client), device(client), someone()
    add_book(client, phone)
    log_in(client, phone, email)
    # Asking often is remembered for a while. After the login, that must not open the old guest
    client.get("/v1/blurts", headers=laptop)

    answer = log_in(client, laptop, email)

    assert (answer["joined"], answer["needs_yes"]) == (True, None)
    assert titles(client, laptop) == ["Godan"]
    add_book(client, laptop, "Malgudi Days")
    assert sorted(titles(client, phone)) == ["Godan", "Malgudi Days"]
    known = app.state.known_readers
    mine = client.portal.call(known.find, app.state.sessions, laptop["Authorization"][7:])  # type: ignore[union-attr]
    theirs = client.portal.call(known.find, app.state.sessions, phone["Authorization"][7:])  # type: ignore[union-attr]
    assert mine == theirs


def test_two_journals_wait_for_a_yes(client: TestClient) -> None:
    phone, laptop, email = device(client), device(client), someone()
    add_book(client, phone)
    log_in(client, phone, email)
    add_book(client, laptop, "Malgudi Days")
    ask(client, laptop, email)

    # Twice, because the code must still work after their yes
    for _ in range(2):
        answer = enter(client, laptop, email).json()
        assert answer["needs_yes"] == {"books": 1}
        assert (answer["email"], answer["joined"], answer["moved_books"]) == (None, False, [])

    assert titles(client, laptop) == ["Malgudi Days"]
    assert titles(client, phone) == ["Godan"]
    assert client.get(LOGIN, headers=laptop).json() == {"email": None}


def test_a_guest_with_only_a_pin_has_something_too(client: TestClient) -> None:
    phone, laptop, email = device(client), device(client), someone()
    log_in(client, phone, email)
    client.post("/v1/pins", headers=laptop, json={"client_id": "a", "text": "A wish."})
    ask(client, laptop, email)

    assert enter(client, laptop, email).json()["needs_yes"] == {"books": 0}


def test_nothing_of_a_reader_is_left_out() -> None:
    """A new table about readers must be in `THEIRS`, or a login could delete what is in it."""
    about_readers = {
        table.name
        for table in Base.metadata.tables.values()
        for key in table.foreign_keys
        if key.column.table.name == "readers"
    }
    # Who they are and how they come in, and numbers for our dashboard
    fine = {"tokens", "emails", "profiles", "invite_uses", "requests", "sarvam_calls"}
    assert {theirs.class_.__tablename__ for theirs in login_rows.THEIRS} == about_readers - fine


def test_the_same_call_again_gives_the_same_answer(client: TestClient) -> None:
    """The first answer can get lost on a weak connection."""
    phone, laptop, email = device(client), device(client), someone()
    log_in(client, phone, email)
    first = log_in(client, laptop, email)

    assert enter(client, laptop, email).json() == first


def test_the_same_call_twice_at_once(client: TestClient) -> None:
    phone, laptop, email = device(client), device(client), someone()
    log_in(client, phone, email)
    ask(client, laptop, email)

    with ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda _: enter(client, laptop, email), range(4)))

    assert {answer.status_code for answer in answers} == {200}
    assert len({answer.text for answer in answers}) == 1


def test_two_devices_add_the_same_new_email_at_once(client: TestClient) -> None:
    both, email = [device(client), device(client)], someone()
    for one in both:
        ask(client, one, email)

    with ThreadPoolExecutor(2) as pool:
        answers = [
            answer.json() for answer in pool.map(lambda who: enter(client, who, email), both)
        ]

    assert sorted(answer["joined"] for answer in answers) == [False, True]
    add_book(client, both[0])
    assert titles(client, both[1]) == ["Godan"]


def test_a_wrong_code(client: TestClient) -> None:
    phone, email = device(client), someone()
    assert problem(enter(client, phone, email)) == WRONG
    ask(client, phone, email)

    assert problem(enter(client, phone, email, "000000")) == WRONG
    assert problem(enter(client, phone, someone())) == WRONG
    assert client.get(LOGIN, headers=phone).json() == {"email": None}
    assert enter(client, phone, email).status_code == 200


def test_the_right_code_is_refused_after_five_wrong_tries(client: TestClient) -> None:
    phone, email = device(client), someone()
    ask(client, phone, email)
    for _ in range(5):
        enter(client, phone, email, "000000")

    assert problem(enter(client, phone, email)) == WRONG

    ask(client, phone, email)
    assert enter(client, phone, email).status_code == 200


def test_a_code_works_only_on_the_device_that_asked(client: TestClient) -> None:
    """Also, a stranger who types someone's email cannot use up or cancel their code."""
    phone, stranger, email = device(client), device(client), someone()
    ask(client, phone, email)

    for _ in range(6):
        assert problem(enter(client, stranger, email)) == WRONG
    ask(client, stranger, email)

    assert enter(client, phone, email).status_code == 200


def test_an_old_code_stops_working(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    phone, email = device(client), someone()
    ask(client, phone, email)
    now = monotonic()
    monkeypatch.setattr(logins, "monotonic", lambda: now + 10 * 60 + 1)

    assert problem(enter(client, phone, email)) == WRONG


def test_only_the_newest_code_counts(client: TestClient, outbox: Outbox) -> None:
    phone, email = device(client), someone()
    codes = iter(["111111", "222222"])
    outbox.new_code = lambda: next(codes)  # type: ignore[method-assign]
    ask(client, phone, email)
    ask(client, phone, email)

    assert problem(enter(client, phone, email, "111111")) == WRONG
    assert enter(client, phone, email, "222222").status_code == 200


def test_nobody_can_find_out_who_uses_blurt(client: TestClient, outbox: Outbox) -> None:
    phone, stranger, known = device(client), device(client), someone()
    log_in(client, phone, known)
    outbox.sent.clear()

    answers = [ask(client, stranger, email) for email in (known, someone())]

    assert [(answer.status_code, answer.content) for answer in answers] == [(204, b"")] * 2
    first, second = ((subject, words) for _, subject, words in outbox.sent)
    assert first == second


def test_someone_who_is_logged_in_cannot_add_another_email(client: TestClient) -> None:
    phone, email, other = device(client), someone(), someone()
    ask(client, phone, other)
    app.state.login_codes, before = logins.Codes(), app.state.login_codes
    log_in(client, phone, email)

    assert problem(ask(client, phone, other)) == (422, "invalid_input")
    # Also with a code from before
    app.state.login_codes = before
    assert problem(enter(client, phone, other)) == (422, "invalid_input")
    assert client.get(LOGIN, headers=phone).json() == {"email": "as…@example.com"}


@pytest.mark.parametrize(
    ("first", "second", "same"),
    [
        ("asha.rao{}@gmail.com", "asharao{}@gmail.com", True),
        ("asharao{}@gmail.com", "Asha.Rao{}+books@googlemail.com", True),
        ("Asha{}@Example.com", "asha{}@example.com", True),
        ("asha{}@example.com", " asha{}@example.com ", True),
        # At work, these can be two people
        ("asha.rao{}@example.com", "asharao{}@example.com", False),
        ("asha{}@example.com", "asha{}+books@example.com", False),
    ],
)
def test_one_inbox_has_one_journal(client: TestClient, first: str, second: str, same: bool) -> None:
    number = uuid4().hex[:10]
    phone, laptop = device(client), device(client)
    log_in(client, phone, first.format(number))

    assert log_in(client, laptop, second.format(number))["joined"] is same


def test_we_send_to_the_address_as_they_typed_it(client: TestClient, outbox: Outbox) -> None:
    ask(client, device(client), "Asha.Rao+books@gmail.com")

    assert outbox.sent[0][0] == "Asha.Rao+books@gmail.com"


@pytest.mark.parametrize(
    "email",
    [
        *("asha", "asha@", "@example.com", "a b@example.com", "asha@example", "+a@gmail.com"),
        *("", "a" * 300, "asha@example.com\nBcc: ravi@example.com", "Asha <asha@example.com>"),
        "आशा@example.com",
    ],
)
def test_an_odd_email_is_refused(client: TestClient, outbox: Outbox, email: str) -> None:
    response = ask(client, device(client), email)

    assert problem(response) == (422, "invalid_input")
    assert not email or email not in response.text
    assert outbox.sent == []


def test_an_address_that_cannot_receive_is_refused(client: TestClient, outbox: Outbox) -> None:
    set_limits(everyone=1, wait=60)
    phone = device(client)
    outbox.receives = False
    assert problem(ask(client, phone, "asha@gmial.con")) == (422, "invalid_input")

    # It was only a typo, so it costs them nothing
    outbox.receives = True
    assert ask(client, phone, someone()).status_code == 204


def test_a_short_wait_between_two_codes(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(wait=60)
    phone, email = device(client), someone()
    ask(client, phone, email)

    response = ask(client, phone, email)

    assert problem(response) == (429, "server_error")
    assert response.json()["error"]["retry"] is True
    assert 0 < int(response.headers["Retry-After"]) <= 60
    # It does not hold up anyone else
    assert ask(client, device(client), email).status_code == 204
    now = monotonic()
    monkeypatch.setattr(limits, "monotonic", lambda: now + 61)
    assert ask(client, phone, email).status_code == 204


@pytest.mark.parametrize("limit", ["email", "device", "address", "everyone"])
def test_each_daily_limit(client: TestClient, outbox: Outbox, limit: str) -> None:
    set_limits(**{limit: 2})
    phone, inbox = device(client), uuid4().hex[:10]
    # Only what this limit counts stays the same. Everyone here has the same internet address
    emails = [f"{inbox}@gmail.com", f"{inbox[0]}.{inbox[1:]}@gmail.com", f"{inbox}+a@gmail.com"]
    tries = [
        (
            phone if limit == "device" else device(client),
            emails[n] if limit == "email" else someone(),
        )
        for n in range(3)
    ]

    answers = [ask(client, who, email) for who, email in tries]

    assert [answer.status_code for answer in answers] == [204, 204, 429]
    assert problem(answers[2]) == (429, "daily_limit")
    assert len(outbox.sent) == 2


def test_a_new_day_starts_the_limits_again(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    set_limits(everyone=1)
    phone = device(client)
    ask(client, phone, someone())
    assert problem(ask(client, phone, someone())) == (429, "daily_limit")

    tomorrow = limits.today() + timedelta(days=1)
    monkeypatch.setattr(limits, "today", lambda: tomorrow)

    assert ask(client, phone, someone()).status_code == 204


def test_an_email_that_was_not_sent_costs_nothing(client: TestClient, outbox: Outbox) -> None:
    set_limits(everyone=1, wait=60)
    phone, email = device(client), someone()
    outbox.problem = MailFailed("status 429")

    response = ask(client, phone, email)

    assert problem(response) == (503, "email_unavailable")
    assert response.json()["error"]["retry"] is True
    assert problem(enter(client, phone, email)) == WRONG
    outbox.problem = None
    assert ask(client, phone, email).status_code == 204


def test_an_email_that_may_have_been_sent_counts(client: TestClient, outbox: Outbox) -> None:
    """It can still arrive, and then its code works."""
    set_limits(everyone=1)
    phone, email = device(client), someone()
    outbox.problem = MailFailed("ReadTimeout", maybe_sent=True)
    assert problem(ask(client, phone, email)) == (503, "email_unavailable")

    assert problem(ask(client, phone, email)) == (429, "daily_limit")
    assert enter(client, phone, email).status_code == 200


def test_while_it_is_closed_nobody_sees_it(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    app.state.login_open = False
    phone, email = device(client), someone()

    for response in (
        client.get(LOGIN, headers=phone),
        ask(client, phone, email),
        enter(client, phone, email),
        client.delete(LOGIN, headers=phone),
        client.delete(f"{LOGIN}/others", headers=phone),
    ):
        assert problem(response) == (404, "not_found")
    for name in ("LOGIN_OPEN", "MAIL_MODE"):
        monkeypatch.delenv(name)
    # The live server opens it on purpose, and never by accident. Nor can it use the fake
    assert (load_settings().login_open, load_settings().mail_mode) == (False, "real")


def test_deleting_everything_frees_the_email(client: TestClient) -> None:
    phone, laptop, email = device(client), device(client), someone()
    log_in(client, phone, email)
    log_in(client, laptop, email)

    client.delete("/v1/me", headers=phone)

    assert client.get(LOGIN, headers=laptop).status_code == 401
    engine = create_engine(load_settings().sqlalchemy_url)
    with engine.connect() as connection:
        query = text("SELECT count(*) FROM emails WHERE address = :email")
        assert connection.scalar(query, {"email": email}) == 0
    engine.dispose()
    assert log_in(client, device(client), email)["joined"] is False


def test_logging_out_stops_only_this_device(client: TestClient) -> None:
    phone, laptop, email = device(client), device(client), someone()
    add_book(client, phone)
    log_in(client, phone, email)
    log_in(client, laptop, email)
    # Asked every few seconds, so we remember for a while who this is
    assert client.get("/v1/blurts", headers=phone).status_code == 200

    assert client.delete(LOGIN, headers=phone).status_code == 204

    for path in ("/v1/me", "/v1/books", "/v1/blurts", LOGIN):
        assert problem(client.get(path, headers=phone)) == (401, "unauthorized")
    # The first answer can get lost. Then this says that it is done
    assert problem(client.delete(LOGIN, headers=phone)) == (401, "unauthorized")
    assert titles(client, laptop) == ["Godan"]


def test_the_journal_waits_when_nobody_is_logged_in(client: TestClient) -> None:
    phone, email = device(client), someone()
    add_book(client, phone)
    log_in(client, phone, email)
    client.delete(LOGIN, headers=phone)

    new_phone = device(client)

    assert titles(client, new_phone) == []
    assert log_in(client, new_phone, email)["joined"] is True
    assert titles(client, new_phone) == ["Godan"]


def test_a_lost_phone_stops_at_once(client: TestClient) -> None:
    lost, laptop, tablet, email = *(device(client) for _ in range(3)), someone()
    stranger = device(client)
    log_in(client, stranger, someone())
    for one in (lost, laptop, tablet):
        log_in(client, one, email)
        assert client.get("/v1/blurts", headers=one).status_code == 200

    assert client.delete(f"{LOGIN}/others", headers=laptop).status_code == 204

    for one in (lost, tablet):
        for path in ("/v1/me", "/v1/blurts"):
            assert client.get(path, headers=one).status_code == 401
        # Nor does it come back with the code from before
        assert enter(client, one, email).status_code == 401
    # Twice is fine, and it is only about this journal
    assert client.delete(f"{LOGIN}/others", headers=laptop).status_code == 204
    for one in (laptop, stranger):
        for path in ("/v1/me", "/v1/blurts"):
            assert client.get(path, headers=one).status_code == 200


def test_a_guest_cannot_lose_their_journal_by_logging_out(client: TestClient) -> None:
    phone = device(client)
    add_book(client, phone)

    for path in (LOGIN, f"{LOGIN}/others"):
        assert problem(client.delete(path, headers=phone)) == (422, "invalid_input")

    assert titles(client, phone) == ["Godan"]


def test_an_email_is_never_in_our_logs(
    client: TestClient, outbox: Outbox, caplog: pytest.LogCaptureFixture
) -> None:
    phone, email = device(client), someone()
    with caplog.at_level("DEBUG"):
        log_in(client, phone, email)
        outbox.problem = MailFailed("status 500")
        ask(client, device(client), email)

    assert "status 500" in caplog.text
    assert email not in caplog.text
    assert CODE not in caplog.text
