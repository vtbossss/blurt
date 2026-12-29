"""Save where people are in a book, and how many pages it has."""

import sqlalchemy as sa
from alembic import op

revision = "d7c3e58a1f46"
down_revision = "b4d90f6a27e8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("entries", sa.Column("page", sa.Integer(), nullable=True))
    op.add_column("books", sa.Column("pages", sa.Integer(), nullable=True))
    op.add_column("catalogue", sa.Column("pages", sa.Integer(), nullable=True))
    # So the live backend gets our books again, now with their pages, and does not wait a week
    op.execute("DELETE FROM refreshes WHERE name = 'popular books'")


def downgrade() -> None:
    op.drop_column("catalogue", "pages")
    op.drop_column("books", "pages")
    op.drop_column("entries", "page")
