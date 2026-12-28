"""Let people say that they felt a blurt too."""

import sqlalchemy as sa
from alembic import op

revision = "e5d27a90c4b1"
down_revision = "c3f81b5d0e92"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "blurt_felt",
        sa.Column("blurt_id", sa.Uuid(), nullable=False),
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["blurt_id"],
            ["blurts.id"],
            name=op.f("fk_blurt_felt_blurt_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"],
            ["readers.id"],
            name=op.f("fk_blurt_felt_reader_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("blurt_id", "reader_id", name=op.f("pk_blurt_felt")),
    )
    op.create_index(op.f("ix_blurt_felt_reader_id"), "blurt_felt", ["reader_id"])


def downgrade() -> None:
    op.drop_table("blurt_felt")
