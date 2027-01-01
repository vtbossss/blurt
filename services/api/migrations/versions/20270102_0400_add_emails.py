"""Add emails, for people who want to find their journal again on another device."""

import sqlalchemy as sa
from alembic import op

revision = "5d9e2b71c4f6"
down_revision = "c7d31f0a8e54"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "emails",
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("address", sa.String(length=254), nullable=False),
        sa.Column("inbox", sa.String(length=254), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"], ["readers.id"], name=op.f("fk_emails_reader_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("reader_id", name=op.f("pk_emails")),
        sa.UniqueConstraint("inbox", name=op.f("uq_emails_inbox")),
    )


def downgrade() -> None:
    op.drop_table("emails")
