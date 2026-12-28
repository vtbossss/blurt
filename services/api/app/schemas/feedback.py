from typing import Annotated, Literal, Self

from pydantic import AfterValidator, BaseModel, model_validator

from app.schemas.text import at_most, something_on_many_lines

# Agreed in docs/api-contract.md. Change it there first
Feeling = Literal["love_it", "okay", "not_for_me"]
Words = Annotated[str, AfterValidator(something_on_many_lines), AfterValidator(at_most(1000))]


class FeedbackRequest(BaseModel):
    """What someone thinks of Blurt. A tap, some words, or both."""

    feeling: Feeling | None = None
    words: Words | None = None

    @model_validator(mode="after")
    def something(self) -> Self:
        if self.feeling is None and self.words is None:
            raise ValueError("Send a feeling, some words, or both")
        return self
