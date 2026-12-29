from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

# The page may be in a language that we cannot speak. Sarvam reads 23
PageLanguage = Annotated[str, StringConstraints(pattern=r"^[a-z]{2,3}-IN$")]


class CheckRequest(BaseModel):
    """Leave out `entry_id` to look at everything they said about the book."""

    entry_id: UUID | None = None


class CheckResponse(BaseModel):
    """What the book says about their thoughts, or a question for them. Never a grade."""

    model_config = ConfigDict(from_attributes=True)

    kind: Literal["ideas", "question", "nothing"]
    got: list[str] = Field(description="Ideas of the book that they told")
    look_again: str | None = Field(description="An idea that they told the other way round")
    also: list[str] = Field(description="Ideas that they have not spoken about")
    question: str | None
    about: str | None = Field(description="Their own takeaway that the question is about")
    about_entry_id: UUID | None
    photos_left: int = Field(description="How many photos they can still send today")
