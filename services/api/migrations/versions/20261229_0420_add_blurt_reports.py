"""Let people report blurts, and hide everything of one person."""

import sqlalchemy as sa
from alembic import op

revision = "c3f81b5d0e92"
down_revision = "a7e2c94b61d3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "blurts",
        sa.Column("status", sa.String(), server_default=sa.text("'shown'"), nullable=False),
    )
    op.create_table(
        "blurt_reports",
        sa.Column("blurt_id", sa.Uuid(), nullable=False),
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("reason", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["blurt_id"],
            ["blurts.id"],
            name=op.f("fk_blurt_reports_blurt_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"],
            ["readers.id"],
            name=op.f("fk_blurt_reports_reader_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("blurt_id", "reader_id", name=op.f("pk_blurt_reports")),
    )
    op.create_index(op.f("ix_blurt_reports_reader_id"), "blurt_reports", ["reader_id"])
    op.create_table(
        "hidden_people",
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("person_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["person_id"],
            ["readers.id"],
            name=op.f("fk_hidden_people_person_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"],
            ["readers.id"],
            name=op.f("fk_hidden_people_reader_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("reader_id", "person_id", name=op.f("pk_hidden_people")),
    )
    op.create_index(op.f("ix_hidden_people_person_id"), "hidden_people", ["person_id"])


def downgrade() -> None:
    op.drop_table("hidden_people")
    op.drop_table("blurt_reports")
    op.drop_column("blurts", "status")
