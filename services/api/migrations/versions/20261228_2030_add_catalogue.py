"""Add our own list of books for the search."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e8a41c6f2d73"
down_revision = "c5e08b7d4a19"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Comes with Postgres. It finds words that look alike
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
    op.create_table(
        "catalogue",
        sa.Column("catalogue_id", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("other_titles", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("author", sa.String(), nullable=False),
        sa.Column("cover_url", sa.String(), nullable=True),
        sa.Column("readers", sa.Integer(), nullable=False),
        sa.Column("editions", sa.Integer(), nullable=False),
        sa.Column("title_words", postgresql.ARRAY(sa.String()), nullable=False),
        sa.Column("words", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("catalogue_id", name=op.f("pk_catalogue")),
    )
    op.create_index(
        "ix_catalogue_words",
        "catalogue",
        ["words"],
        postgresql_using="gin",
        postgresql_ops={"words": "gin_trgm_ops"},
    )
    op.create_table(
        "refreshes",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("name", name=op.f("pk_refreshes")),
    )


def downgrade() -> None:
    op.drop_table("refreshes")
    op.drop_table("catalogue")
    op.execute("DROP EXTENSION IF EXISTS pg_trgm")
