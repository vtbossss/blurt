"""Forget the recaps of a whole book that are only a copy of the one of the last time.

They could leave out how the book began. The next time someone opens one, we make a real one.
"""

from alembic import op

revision = "b4d90f6a27e8"
down_revision = "e5d27a90c4b1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "DELETE FROM recaps AS whole USING recaps AS recent"
        " WHERE whole.scope = 'whole_book' AND recent.scope = 'recent'"
        " AND whole.book_id = recent.book_id AND whole.text_spoken = recent.text_spoken"
    )


def downgrade() -> None:
    """Nothing to put back. A recap is made again when someone opens it."""
