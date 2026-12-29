"""Start each membership at the current snapshot, without backfilling history."""

from alembic import op

revision = "0015"
down_revision = "0014"


def upgrade() -> None:
    op.execute("""ALTER TABLE placements
 ADD COLUMN added_at timestamptz NOT NULL DEFAULT now(),
 ADD COLUMN added_by uuid REFERENCES users""")
    op.execute("""ALTER TABLE board_members
 ADD COLUMN seen_through timestamptz NOT NULL DEFAULT now()""")
    op.execute("CREATE INDEX placements_by_board ON placements(board_id,added_at)")


def downgrade() -> None:
    op.execute("ALTER TABLE board_members DROP COLUMN seen_through")
    op.execute("ALTER TABLE placements DROP COLUMN added_at, DROP COLUMN added_by")
