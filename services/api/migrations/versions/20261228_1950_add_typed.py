"""Say if an entry was typed or spoken."""

import sqlalchemy as sa
from alembic import op

revision = "c5e08b7d4a19"
down_revision = "d1fca77a05fb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Nobody could type in the app before this, so all earlier ones were spoken
    op.add_column(
        "entries", sa.Column("typed", sa.Boolean(), server_default=sa.text("false"), nullable=False)
    )


def downgrade() -> None:
    op.drop_column("entries", "typed")
