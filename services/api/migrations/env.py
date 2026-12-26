"""Runs database changes against DATABASE_URL."""

from alembic import context
from sqlalchemy import create_engine

from app.core.settings import load_settings
from app.repositories.tables import Base

engine = create_engine(load_settings().sqlalchemy_url)

with engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
