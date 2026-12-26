from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import health
from app.core.settings import load_settings
from app.repositories.database import create_engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.engine = create_engine(load_settings().sqlalchemy_url)
    yield
    await app.state.engine.dispose()


app = FastAPI(title="Blurt API", version="0.1.0", lifespan=lifespan)
app.include_router(health.router)
