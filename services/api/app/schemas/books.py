from pydantic import BaseModel, ConfigDict


class BookMatch(BaseModel):
    """A book in the catalogue that the reader may mean. Not saved until they add it."""

    model_config = ConfigDict(from_attributes=True)

    title: str
    author: str
    cover_url: str | None
    catalogue_id: str
