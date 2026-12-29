"""Save which event of our map of a book an entry tells, to learn where in the book it is."""

import sqlalchemy as sa
from alembic import op

revision = "a94c0d7be215"
down_revision = "f1b86d29c3a7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("entries", sa.Column("event", sa.String(), nullable=True))
    op.create_index(op.f("ix_entries_event"), "entries", ["event"])


def downgrade() -> None:
    op.drop_index(op.f("ix_entries_event"), table_name="entries")
    op.drop_column("entries", "event")
