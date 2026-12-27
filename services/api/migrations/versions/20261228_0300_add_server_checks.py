"""Remember how the live server is doing, for our private dashboard."""

import sqlalchemy as sa
from alembic import op

revision = "7f0a3d9c21be"
down_revision = "c41d7e08b6a3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "server_checks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("backend_up", sa.Boolean(), nullable=False),
        sa.Column("app_up", sa.Boolean(), nullable=False),
        sa.Column("memory_used", sa.Float(), nullable=False),
        sa.Column("disk_used", sa.Float(), nullable=False),
        sa.Column("backup_hours", sa.Float(), nullable=True),
        sa.Column("copy_hours", sa.Float(), nullable=True),
        sa.Column("backend_version", sa.String(), nullable=True),
        sa.Column("app_version", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_server_checks")),
    )
    op.create_index(op.f("ix_server_checks_created_at"), "server_checks", ["created_at"])


def downgrade() -> None:
    op.drop_table("server_checks")
