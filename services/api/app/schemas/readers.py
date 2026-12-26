from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NewReaderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reader_id: UUID
    token: str
