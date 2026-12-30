"""Remember which entries begin a session because of "New journal", and forget the recaps that say
"Last time" in the middle.

The next time someone opens one of those, we make a right one. With only one entry in a book, the
recap is right already, so it stays.
"""

import sqlalchemy as sa
from alembic import op

revision = "e4a17c60d92b"
down_revision = "b26f9d4e7c03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "entries", sa.Column("new_session", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.execute(
        "DELETE FROM recaps WHERE book_id IN"
        " (SELECT book_id FROM entries GROUP BY book_id HAVING count(*) > 1)"
    )


def downgrade() -> None:
    op.drop_column("entries", "new_session")
