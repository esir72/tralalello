from alembic import op

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    op.execute("ALTER TABLE tasks ADD COLUMN assigned_by uuid REFERENCES users")
    op.execute("""CREATE TABLE notifications(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 recipient uuid NOT NULL REFERENCES users ON DELETE CASCADE,
 actor uuid NOT NULL REFERENCES users, kind text NOT NULL,
 task_id uuid REFERENCES tasks ON DELETE CASCADE,
 board_id uuid REFERENCES boards ON DELETE CASCADE,
 comment_id uuid REFERENCES comments ON DELETE CASCADE,
 created timestamptz NOT NULL DEFAULT clock_timestamp(), seen boolean NOT NULL DEFAULT false,
 CHECK(recipient<>actor), CHECK(task_id IS NOT NULL OR board_id IS NOT NULL))""")
    op.execute("CREATE INDEX notification_feed ON notifications(recipient,created DESC,id DESC)")
    op.execute("""CREATE FUNCTION notify_recipient() RETURNS trigger LANGUAGE plpgsql AS $$
 BEGIN
 INSERT INTO revisions(user_id,version) VALUES(NEW.recipient,1)
 ON CONFLICT(user_id) DO UPDATE SET version=revisions.version+1;
 RETURN NULL;
 END $$""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE ON notifications
 FOR EACH ROW EXECUTE FUNCTION notify_recipient()""")


def downgrade() -> None:
    op.execute("DROP TABLE notifications")
    op.execute("DROP FUNCTION notify_recipient()")
    op.execute("ALTER TABLE tasks DROP COLUMN assigned_by")
