from fastapi import APIRouter, Request, Response, status

from app.repositories.database import is_reachable
from app.schemas.health import Health

router = APIRouter()


@router.get("/health", responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Health}})
async def get_health(request: Request, response: Response) -> Health:
    """Say whether the backend is running and can reach its database."""
    if await is_reachable(request.app.state.engine):
        return Health(status="ok", database="ok")
    response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Health(status="error", database="unreachable")
