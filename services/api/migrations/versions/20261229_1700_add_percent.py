"""Save how much of a book someone has read, if they say it as a share."""

import sqlalchemy as sa
from alembic import op

revision = "f1b86d29c3a7"
down_revision = "d7c3e58a1f46"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("entries", sa.Column("percent", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("entries", "percent")
