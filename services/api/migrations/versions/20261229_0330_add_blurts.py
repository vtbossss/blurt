"""Add blurts, and the made-up names of who wrote them."""

import sqlalchemy as sa
from alembic import op

revision = "a7e2c94b61d3"
down_revision = "f5a83d1c7e40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "blurt_names",
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["reader_id"],
            ["readers.id"],
            name=op.f("fk_blurt_names_reader_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("reader_id", name=op.f("pk_blurt_names")),
        sa.UniqueConstraint("number", name=op.f("uq_blurt_names_number")),
    )
    op.create_table(
        "blurts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("author", sa.String(), nullable=False),
        sa.Column("cover_url", sa.String(), nullable=True),
        sa.Column("catalogue_id", sa.String(), nullable=True),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("language", sa.String(), nullable=True),
        sa.Column("spoiler", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["author_id"],
            ["blurt_names.reader_id"],
            name=op.f("fk_blurts_author_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_blurts")),
        sa.UniqueConstraint("author_id", "client_id", name=op.f("uq_blurts_author_id")),
        sa.UniqueConstraint("number", name=op.f("uq_blurts_number")),
    )


def downgrade() -> None:
    op.drop_table("blurts")
    op.drop_table("blurt_names")
