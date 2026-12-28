from fastapi import APIRouter, Request

from app.api.reader import CurrentReader
from app.schemas.profile import ProfileChange, ProfileResponse
from app.services import profiles

router = APIRouter(prefix="/v1/me/profile")


@router.get("")
async def get_profile(request: Request, reader: CurrentReader) -> ProfileResponse:
    """What the reader says about themselves. Everyone starts without a name."""
    return ProfileResponse.model_validate(
        await profiles.find(request.app.state.sessions, reader.id)
    )


@router.patch("")
async def change_profile(
    request: Request, reader: CurrentReader, change: ProfileChange
) -> ProfileResponse:
    """Change any of it. Leave a field out to keep it."""
    changed = await profiles.change(
        request.app.state.sessions, reader.id, change.model_dump(exclude_unset=True)
    )
    return ProfileResponse.model_validate(changed)
