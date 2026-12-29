"""Forget the recaps that say the same sentence twice.

After very short notes, a recap could tell the first one two times, and leave out the other. The
next time someone opens one, we make a right one.
"""

from alembic import op

revision = "c8e15b7f3a92"
down_revision = "d7c3e58a1f46"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Our opening words come before the first sentence, so one can be the end of the other
    op.execute(
        "DELETE FROM recaps AS recap USING ("
        " SELECT recaps.id, said.place, lower(btrim(said.sentence, ' .?!।')) AS words"
        " FROM recaps, regexp_split_to_table(text_spoken, '[.?!।]+\\s*')"
        " WITH ORDINALITY AS said (sentence, place)"
        ") AS first, ("
        " SELECT recaps.id, said.place, lower(btrim(said.sentence, ' .?!।')) AS words"
        " FROM recaps, regexp_split_to_table(text_spoken, '[.?!।]+\\s*')"
        " WITH ORDINALITY AS said (sentence, place)"
        ") AS again"
        " WHERE recap.id = first.id AND first.id = again.id AND first.place <> again.place"
        " AND again.words <> ''"
        " AND (first.words = again.words OR first.words LIKE '%, ' || again.words)"
    )


def downgrade() -> None:
    """Nothing to put back. A recap is made again when someone opens it."""
