from alembic import op

revision = "0012"
down_revision = "0011"


def upgrade() -> None:
    op.execute("""CREATE TABLE attachments(
 id uuid PRIMARY KEY, task_id uuid NOT NULL REFERENCES tasks ON DELETE CASCADE,
 uploader uuid NOT NULL REFERENCES users, name text NOT NULL,
 size integer NOT NULL CHECK(size BETWEEN 1 AND 26214400),
 created timestamptz NOT NULL DEFAULT now())""")
    op.execute("CREATE INDEX attachment_order ON attachments(task_id,created)")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR DELETE ON attachments
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")
    op.execute("CREATE TABLE discarded_objects(id uuid PRIMARY KEY)")
    op.execute("""CREATE FUNCTION discard_file() RETURNS trigger LANGUAGE plpgsql AS $$
 BEGIN
 INSERT INTO discarded_objects VALUES(OLD.id);
 RETURN NULL;
 END $$""")
    op.execute("""CREATE TRIGGER discard AFTER DELETE ON attachments
 FOR EACH ROW EXECUTE FUNCTION discard_file()""")


def downgrade() -> None:
    op.execute("DROP TABLE attachments, discarded_objects")
    op.execute("DROP FUNCTION discard_file()")
