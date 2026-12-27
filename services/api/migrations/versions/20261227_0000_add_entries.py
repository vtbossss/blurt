"""Add the entries table."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "9f3365f14f5d"
down_revision = "e638b0b10369"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("book_id", sa.Uuid(), nullable=False),
        sa.Column("client_id", sa.String(), nullable=False),
        sa.Column("chapter", sa.String(), nullable=False),
        sa.Column("language", sa.String(), nullable=True),
        sa.Column("transcript", sa.String(), nullable=False),
        sa.Column("transcript_shown", sa.String(), nullable=False),
        sa.Column("takeaways", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("mood", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["book_id"], ["books.id"], name=op.f("fk_entries_book_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_entries")),
        sa.UniqueConstraint("book_id", "client_id", name=op.f("uq_entries_book_id")),
    )


def downgrade() -> None:
    op.drop_table("entries")
