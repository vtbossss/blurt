"""Keep a recap for each session too, next to those of the last time and of the whole book.

The recaps that people have stay as they are. The version before this one can use the new table too.
"""

import sqlalchemy as sa
from alembic import op

revision = "d8f42b6c1e93"
down_revision = "5d9e2b71c4f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("recaps", sa.Column("first_entry_id", sa.Uuid(), nullable=True))
    op.drop_constraint(op.f("uq_recaps_book_id"), "recaps", type_="unique")
    op.create_unique_constraint(
        op.f("uq_recaps_book_id"),
        "recaps",
        ["book_id", "scope", "first_entry_id"],
        postgresql_nulls_not_distinct=True,
    )


def downgrade() -> None:
    op.execute("DELETE FROM recaps WHERE scope = 'session'")
    op.drop_constraint(op.f("uq_recaps_book_id"), "recaps", type_="unique")
    op.create_unique_constraint(op.f("uq_recaps_book_id"), "recaps", ["book_id", "scope"])
    op.drop_column("recaps", "first_entry_id")
