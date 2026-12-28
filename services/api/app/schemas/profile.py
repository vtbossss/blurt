from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict

from app.schemas.text import at_most, on_one_line

# Agreed in docs/api-contract.md. Change them there first
CardColours = Literal["fever", "monsoon", "marigold", "dream"]
CardPicture = Literal["books", "letter"]
Name = Annotated[str, AfterValidator(on_one_line), AfterValidator(at_most(40))]
AboutLine = Annotated[str, AfterValidator(on_one_line), AfterValidator(at_most(120))]


class ProfileResponse(BaseModel):
    """What the reader says about themselves. `card_colours` is `null` for the same as the app."""

    model_config = ConfigDict(from_attributes=True)

    name: str
    line: str
    card_colours: CardColours | None
    card_picture: CardPicture


class ProfileChange(BaseModel):
    """Leave one out to keep it."""

    name: Name = ""
    line: AboutLine = ""
    card_colours: CardColours | None = None
    card_picture: CardPicture = "books"
