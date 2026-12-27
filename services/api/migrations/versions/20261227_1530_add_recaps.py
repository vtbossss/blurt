"""Add saved recaps, and count new ones each day."""

import sqlalchemy as sa
from alembic import op

revision = "5b1e0c7a92d4"
down_revision = "9f3365f14f5d"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "recaps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("book_id", sa.Uuid(), nullable=False),
        sa.Column("scope", sa.String(), nullable=False),
        sa.Column("language", sa.String(), nullable=False),
        sa.Column("text_spoken", sa.String(), nullable=False),
        sa.Column("text_shown", sa.String(), nullable=False),
        sa.Column("audio", sa.LargeBinary(), nullable=False),
        sa.Column("seconds", sa.Float(), nullable=False),
        sa.Column("newest_entry_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["book_id"], ["books.id"], name=op.f("fk_recaps_book_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recaps")),
        sa.UniqueConstraint("book_id", "scope", name=op.f("uq_recaps_book_id")),
    )
    op.create_table(
        "recap_use",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("who", sa.String(), nullable=False),
        sa.Column("recaps", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("day", "who", name=op.f("pk_recap_use")),
    )


def downgrade() -> None:
    op.drop_table("recap_use")
    op.drop_table("recaps")
