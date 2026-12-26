from fastapi import APIRouter, Request, status

from app.schemas.readers import NewReaderResponse
from app.services import readers

router = APIRouter(prefix="/v1")


@router.post("/readers", status_code=status.HTTP_201_CREATED)
async def create_reader(request: Request) -> NewReaderResponse:
    """Start as a guest. The token is shown only this once, so the app must keep it."""
    return NewReaderResponse.model_validate(await readers.create(request.app.state.sessions))
