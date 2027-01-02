"""Emails that people type. One inbox must never have two journals."""

from dataclasses import dataclass

from email_validator import EmailNotValidError, validate_email

from app.core.errors import ApiError

GMAIL = {"gmail.com", "googlemail.com"}


@dataclass(frozen=True)
class Inbox:
    # As they typed it. We send to this one
    address: str
    # The same for every way to write it
    name: str


def read(typed: str) -> Inbox:
    try:
        # Only its shape. If it takes emails is a question for the network
        email = validate_email(typed.strip(), check_deliverability=False, allow_smtputf8=False)
    except EmailNotValidError:
        raise does_not_work() from None
    user, domain = email.local_part.lower(), email.ascii_domain.lower()
    if domain in GMAIL:
        # Google: dots do not matter, and neither does a "+" with what follows. Only for its own
        # addresses: at a school or at work, a dot can be another person
        user, domain = user.partition("+")[0].replace(".", ""), "gmail.com"
        if not user:
            raise does_not_work()
    return Inbox(address=email.ascii_email or email.normalized, name=f"{user}@{domain}")


def shorten(address: str) -> str:
    """Enough for them to know which one it is, and too little for anyone else."""
    user, _, domain = address.rpartition("@")
    return f"{user[: 2 if len(user) > 2 else 1]}…@{domain}"


def does_not_work() -> ApiError:
    return ApiError(422, "invalid_input", "That email doesn't look right.")
