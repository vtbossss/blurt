"""Add circles, who is in them, their shared thoughts, and invites to them."""

import sqlalchemy as sa
from alembic import op

revision = "d1fca77a05fb"
down_revision = "f366d827a922"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "circles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("author", sa.String(), nullable=False),
        sa.Column("cover_url", sa.String(), nullable=True),
        sa.Column("catalogue_id", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_circles")),
    )
    op.create_table(
        "circle_members",
        sa.Column("circle_id", sa.Uuid(), nullable=False),
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("place", sa.Integer(), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["circle_id"],
            ["circles.id"],
            name=op.f("fk_circle_members_circle_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"],
            ["readers.id"],
            name=op.f("fk_circle_members_reader_id"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("circle_id", "reader_id", name=op.f("pk_circle_members")),
    )
    op.create_index(
        op.f("ix_circle_members_reader_id"), "circle_members", ["reader_id"], unique=False
    )
    op.create_table(
        "thoughts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("circle_id", sa.Uuid(), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=False),
        sa.Column("entry_id", sa.Uuid(), nullable=False),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("same_text", sa.String(length=64), nullable=False),
        sa.Column("hidden", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["circle_id", "author_id"],
            ["circle_members.circle_id", "circle_members.reader_id"],
            name=op.f("fk_thoughts_circle_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["entry_id"], ["entries.id"], name=op.f("fk_thoughts_entry_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_thoughts")),
        sa.UniqueConstraint(
            "circle_id", "entry_id", "same_text", name=op.f("uq_thoughts_circle_id")
        ),
    )
    op.create_index(op.f("ix_thoughts_entry_id"), "thoughts", ["entry_id"], unique=False)
    op.add_column("invites", sa.Column("circle_id", sa.Uuid(), nullable=True))
    op.create_index(op.f("ix_invites_circle_id"), "invites", ["circle_id"], unique=False)
    op.create_foreign_key(
        op.f("fk_invites_circle_id"),
        "invites",
        "circles",
        ["circle_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("fk_invites_circle_id"), "invites", type_="foreignkey")
    op.drop_index(op.f("ix_invites_circle_id"), table_name="invites")
    op.drop_column("invites", "circle_id")
    op.drop_index(op.f("ix_thoughts_entry_id"), table_name="thoughts")
    op.drop_table("thoughts")
    op.drop_index(op.f("ix_circle_members_reader_id"), table_name="circle_members")
    op.drop_table("circle_members")
    op.drop_table("circles")
