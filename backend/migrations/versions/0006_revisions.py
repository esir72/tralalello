from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.execute("""CREATE TABLE revisions(user_id uuid PRIMARY KEY, version bigint NOT NULL)""")
    op.execute("""CREATE FUNCTION bump_revision() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
 item jsonb := CASE WHEN TG_OP='DELETE' THEN to_jsonb(OLD) ELSE to_jsonb(NEW) END;
 bid uuid := (item->>'board_id')::uuid;
 tid uuid := (item->>'task_id')::uuid;
BEGIN
 IF TG_TABLE_NAME='boards' THEN bid:=(item->>'id')::uuid; END IF;
 IF TG_TABLE_NAME='tasks' THEN tid:=(item->>'id')::uuid; END IF;
 INSERT INTO revisions(user_id,version)
 SELECT DISTINCT who,1 FROM (
  SELECT user_id who FROM board_members WHERE board_id=bid
  UNION ALL SELECT (item->>'user_id')::uuid
  UNION ALL SELECT (item->>'creator_id')::uuid
  UNION ALL SELECT creator_id FROM tasks WHERE id=tid
  UNION ALL SELECT user_id FROM board_members JOIN placements USING(board_id)
   WHERE task_id=tid AND TG_TABLE_NAME!='placements'
 ) affected WHERE who IS NOT NULL ORDER BY who
 ON CONFLICT (user_id) DO UPDATE SET version=revisions.version+1;
 RETURN NULL;
END $$""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE OR DELETE ON boards
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE OR DELETE ON board_members
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE OR DELETE ON columns
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE OR DELETE ON placements
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE OR DELETE ON tasks
 FOR EACH ROW EXECUTE FUNCTION bump_revision()""")


def downgrade() -> None:
    op.execute("""DROP FUNCTION bump_revision() CASCADE""")
    op.execute("""DROP TABLE revisions""")
