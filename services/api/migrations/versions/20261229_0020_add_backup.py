"""Say which account paid for a call to Sarvam."""

import sqlalchemy as sa
from alembic import op

revision = "f5a83d1c7e40"
down_revision = "d41c7ea9b265"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "sarvam_calls",
        sa.Column("backup", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )


def downgrade() -> None:
    op.drop_column("sarvam_calls", "backup")
