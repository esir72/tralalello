"""Record actual work times independently for each task placement."""

from alembic import op

revision = "0020"
down_revision = "0019"


def upgrade() -> None:
    op.execute("""ALTER TABLE placements
        ADD COLUMN started_at timestamptz,
        ADD COLUMN finished_at timestamptz,
        ADD CONSTRAINT placement_work_order CHECK (finished_at >= started_at)""")
    # Only untouched placements with a real insertion timestamp can be dated.
    op.execute("""UPDATE placements p SET
        started_at = CASE WHEN NOT c.completed THEN p.added_at END,
        finished_at = CASE WHEN c.completed THEN p.added_at END
        FROM columns c WHERE c.id=p.column_id AND c.board_id=p.board_id
        AND p.version=1 AND p.added_by IS NOT NULL AND NOT c.backlog
        AND (c.completed OR lower(trim(c.title)) IN ('в работе', 'в процессе', 'in progress'))""")


def downgrade() -> None:
    op.execute("ALTER TABLE placements DROP COLUMN started_at, DROP COLUMN finished_at")
