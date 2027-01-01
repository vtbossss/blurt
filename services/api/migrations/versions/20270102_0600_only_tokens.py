"""From now on, only the table `tokens` says which journal a token opens, so that logging out works.

Copy every token that is only in the old column, and then empty it. The version before this one
looks in `tokens` too, so everyone keeps their journal, also if we go back to it. The column itself
goes in a later update: that version cannot run without it.
"""

import sqlalchemy as sa
from alembic import op

revision = "a63be90d27f1"
down_revision = "5d9e2b71c4f6"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "INSERT INTO tokens (token_hash, reader_id)"
        " SELECT token_hash, id FROM readers ON CONFLICT DO NOTHING"
    )
    op.alter_column("readers", "token_hash", existing_type=sa.String(length=64), nullable=True)
    op.execute("UPDATE readers SET token_hash = NULL")


def downgrade() -> None:
    # Someone who logged out everywhere has no token. They get one that opens nothing
    op.execute(
        "UPDATE readers SET token_hash = coalesce("
        "(SELECT min(token_hash) FROM tokens WHERE reader_id = readers.id), 'none ' || id)"
        " WHERE token_hash IS NULL"
    )
    op.alter_column("readers", "token_hash", existing_type=sa.String(length=64), nullable=False)
