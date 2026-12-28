"""Add friends, their invites, and books that friends do not see."""

import sqlalchemy as sa
from alembic import op

revision = "f366d827a922"
down_revision = "7c2f51ab90e4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "friendships",
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("friend_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["friend_id"], ["readers.id"], name=op.f("fk_friendships_friend_id"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"], ["readers.id"], name=op.f("fk_friendships_reader_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("reader_id", "friend_id", name=op.f("pk_friendships")),
    )
    op.create_index(op.f("ix_friendships_friend_id"), "friendships", ["friend_id"], unique=False)
    op.create_table(
        "invites",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"], ["readers.id"], name=op.f("fk_invites_reader_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_invites")),
        sa.UniqueConstraint("code_hash", name=op.f("uq_invites_code_hash")),
    )
    op.create_index(op.f("ix_invites_reader_id"), "invites", ["reader_id"], unique=False)
    op.create_table(
        "invite_uses",
        sa.Column("invite_id", sa.Uuid(), nullable=False),
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["invite_id"], ["invites.id"], name=op.f("fk_invite_uses_invite_id"), ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["reader_id"], ["readers.id"], name=op.f("fk_invite_uses_reader_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("invite_id", "reader_id", name=op.f("pk_invite_uses")),
    )
    op.create_index(op.f("ix_invite_uses_reader_id"), "invite_uses", ["reader_id"], unique=False)
    op.add_column(
        "books",
        sa.Column(
            "hidden_from_friends", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )


def downgrade() -> None:
    op.drop_column("books", "hidden_from_friends")
    op.drop_index(op.f("ix_invite_uses_reader_id"), table_name="invite_uses")
    op.drop_table("invite_uses")
    op.drop_index(op.f("ix_invites_reader_id"), table_name="invites")
    op.drop_table("invites")
    op.drop_index(op.f("ix_friendships_friend_id"), table_name="friendships")
    op.drop_table("friendships")
