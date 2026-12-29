"""For the check with the book: if an entry has an idea, photos a day, and ideas of more books."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a7d30e5c91b4"
down_revision = "f1b86d29c3a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "entries", sa.Column("has_idea", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.create_table(
        "photo_use",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("who", sa.String(), nullable=False),
        sa.Column("photos", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("day", "who", name=op.f("pk_photo_use")),
    )
    op.create_table(
        "book_ideas",
        sa.Column("catalogue_id", sa.String(), nullable=False),
        sa.Column("page", sa.String(), nullable=True),
        sa.Column("ideas", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("catalogue_id", name=op.f("pk_book_ideas")),
    )


def downgrade() -> None:
    op.drop_table("book_ideas")
    op.drop_table("photo_use")
    op.drop_column("entries", "has_idea")
