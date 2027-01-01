"""Give tokens their own table, so that one journal can later open on several devices.

Everyone's token is copied, and the old column stays as it is. So everyone keeps their journal, also
if we go back to the version before this one.
"""

import sqlalchemy as sa
from alembic import op

revision = "c7d31f0a8e54"
down_revision = "e4a17c60d92b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tokens",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("reader_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["reader_id"], ["readers.id"], name=op.f("fk_tokens_reader_id"), ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("token_hash", name=op.f("pk_tokens")),
    )
    op.create_index(op.f("ix_tokens_reader_id"), "tokens", ["reader_id"], unique=False)
    op.execute("INSERT INTO tokens (token_hash, reader_id) SELECT token_hash, id FROM readers")


def downgrade() -> None:
    op.drop_index(op.f("ix_tokens_reader_id"), table_name="tokens")
    op.drop_table("tokens")
