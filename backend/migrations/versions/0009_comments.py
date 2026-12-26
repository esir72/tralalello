from alembic import op

revision = "0009"
down_revision = "0008"


def upgrade() -> None:
    op.execute("""CREATE TABLE comments(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),task_id uuid NOT NULL REFERENCES tasks
 ON DELETE CASCADE,author_id uuid NOT NULL REFERENCES users,
 message text NOT NULL,created timestamptz NOT NULL DEFAULT now())""")
    op.execute("""CREATE INDEX thread_order ON comments(task_id,created)""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT ON comments
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")


def downgrade() -> None:
    op.execute("""DROP TABLE comments""")
