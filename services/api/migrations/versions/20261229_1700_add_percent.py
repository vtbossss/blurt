"""Save how much of a book someone has read: what they say, and what we suggest."""

import sqlalchemy as sa
from alembic import op

revision = "f1b86d29c3a7"
down_revision = "d7c3e58a1f46"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("entries", sa.Column("percent", sa.Integer(), nullable=True))
    op.add_column("entries", sa.Column("at_least", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("entries", "at_least")
    op.drop_column("entries", "percent")
