"""Database tables. After a change here, run `make db-migration name=...`."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, MetaData, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Fixed names, so a later migration can find and change these
    metadata = MetaData(
        naming_convention={
            "pk": "pk_%(table_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
        }
    )


class Reader(Base):
    """Someone using Blurt. Everyone starts as a guest: no name, no email."""

    __tablename__ = "readers"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    # The token itself is never saved
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    # Empty until the reader chooses
    language: Mapped[str | None]
    script: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
