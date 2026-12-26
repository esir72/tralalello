from alembic import op

revision = "0008"
down_revision = "0007"


def upgrade() -> None:
    op.execute("""ALTER TABLE tasks ADD COLUMN priority text NOT NULL DEFAULT 'normal',
 ADD COLUMN due date, ADD COLUMN labels text[] NOT NULL DEFAULT '{}',
 ADD COLUMN checklist jsonb NOT NULL DEFAULT '[]',
 ADD COLUMN assignee uuid REFERENCES users ON DELETE SET NULL""")


def downgrade() -> None:
    op.execute("""ALTER TABLE tasks DROP COLUMN priority,DROP COLUMN due,DROP COLUMN labels,
 DROP COLUMN checklist,DROP COLUMN assignee""")
