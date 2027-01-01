"""Forget the requests of our own tests, so the dashboard stops counting them as people.

From now on, tests leave no rows. This takes away those from before. Each run of `make api-try`
asks for a language that does not exist, and for an empty search. The app never does either. What
Sarvam charged stays.
"""

from alembic import op

revision = "b26f9d4e7c03"
down_revision = "a94c0d7be215"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Most test guests delete themselves, so their rows have no reader. Those are the ones without
    # a reader in the 20 seconds that a run takes
    op.execute(
        "WITH refused AS ("
        " SELECT reader_id, endpoint, created_at FROM requests"
        " WHERE status = 422 AND error_code = 'invalid_input'"
        " AND endpoint IN ('PATCH /v1/me', 'GET /v1/books/search')"
        ") DELETE FROM requests WHERE reader_id IN (SELECT reader_id FROM refused)"
        " OR (reader_id IS NULL AND EXISTS ("
        " SELECT FROM refused WHERE refused.endpoint = 'PATCH /v1/me'"
        " AND requests.created_at BETWEEN refused.created_at - interval '3 seconds'"
        " AND refused.created_at + interval '20 seconds'))"
    )


def downgrade() -> None:
    """Nothing to put back. These rows were only our own tests."""
