"""For a field that we add to an answer later."""

from pydantic.config import JsonDict


def without_default(schema: JsonDict) -> None:
    """We always send the field. But the app has copies from before, and sample books of its own, so
    its types must say that it can be missing."""
    schema.pop("default", None)
