from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import health, readers
from app.core.errors import add_error_handlers
from app.core.settings import load_settings
from app.repositories.database import create_engine, create_sessions
from app.schemas.errors import ErrorResponse


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.engine = create_engine(load_settings().sqlalchemy_url)
    app.state.sessions = create_sessions(app.state.engine)
    yield
    await app.state.engine.dispose()


app = FastAPI(
    title="Blurt API",
    version="0.1.0",
    lifespan=lifespan,
    # Tells the generated app client that every endpoint can answer with an error
    responses={"default": {"model": ErrorResponse, "description": "Error"}},
)
add_error_handlers(app)
app.include_router(health.router)
app.include_router(readers.router)
