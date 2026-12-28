"""Add who speaks a reader's recaps: a woman or a man."""

import sqlalchemy as sa
from alembic import op

revision = "d41c7ea9b265"
down_revision = "b7d2f0a95c18"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("readers", sa.Column("voice", sa.String(), nullable=True))


def downgrade() -> None:
    op.drop_column("readers", "voice")
