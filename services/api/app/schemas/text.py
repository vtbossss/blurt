import re

CONTROL_CHARACTERS = re.compile(r"[\x00-\x1f\x7f]")


def on_one_line(text: str) -> str:
    """Without line breaks, double spaces or characters the database cannot save."""
    return " ".join(CONTROL_CHARACTERS.sub(" ", text).split())


def something_on_one_line(text: str) -> str:
    line = on_one_line(text)
    if not line:
        raise ValueError("There is nothing in it")
    return line
