import re
from collections.abc import Callable

CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")
LINE_BREAKS = re.compile(r"\r\n?")


def on_one_line(text: str) -> str:
    """Without line breaks, double spaces or characters the database cannot save."""
    return " ".join(CONTROL_CHARACTERS.sub(" ", text).split())


def something_on_one_line(text: str) -> str:
    line = on_one_line(text)
    if not line:
        raise ValueError("There is nothing in it")
    return line


def something_on_many_lines(text: str) -> str:
    """As they typed it, only without empty ends and characters the database cannot save."""
    lines = LINE_BREAKS.sub("\n", text).split("\n")
    typed = "\n".join(CONTROL_CHARACTERS.sub(" ", line).rstrip() for line in lines).strip()
    if not typed:
        raise ValueError("There is nothing in it")
    return typed


def at_most(letters: int) -> Callable[[str], str]:
    """Counts what is left after tidying, so a space at the end never makes a text too long."""

    def check(text: str) -> str:
        if len(text) > letters:
            raise ValueError("It is too long")
        return text

    return check
