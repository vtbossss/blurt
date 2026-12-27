"""Remember who spoke a recap, and what did not sound right."""

import sqlalchemy as sa
from alembic import op

revision = "c41d7e08b6a3"
down_revision = "5b1e0c7a92d4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("recaps", sa.Column("voice", sa.String(), nullable=True))
    op.add_column("recaps", sa.Column("mood", sa.String(), nullable=True))
    op.create_table(
        "recap_feedback",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("scope", sa.String(), nullable=False),
        sa.Column("language", sa.String(), nullable=False),
        sa.Column("voice", sa.String(), nullable=True),
        sa.Column("mood", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recap_feedback")),
    )


def downgrade() -> None:
    op.drop_table("recap_feedback")
    op.drop_column("recaps", "mood")
    op.drop_column("recaps", "voice")
