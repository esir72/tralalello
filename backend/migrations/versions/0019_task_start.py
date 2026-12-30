"""Shared start date for scheduled tasks."""

from alembic import op

revision = "0019"
down_revision = "0018"


def upgrade() -> None:
    op.execute("ALTER TABLE tasks ADD COLUMN start_date date")
    op.execute("""ALTER TABLE tasks ADD CONSTRAINT task_interval
        CHECK (start_date IS NULL OR (due IS NOT NULL AND start_date <= due))""")


def downgrade() -> None:
    op.execute("ALTER TABLE tasks DROP COLUMN start_date")
