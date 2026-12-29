"""Per-member read positions on individual placements."""

from alembic import op

revision = "0016"
down_revision = "0015"


def upgrade() -> None:
    op.execute("""CREATE TABLE card_reads(
 board_id uuid NOT NULL,user_id uuid NOT NULL,task_id uuid NOT NULL,
 seen_through timestamptz NOT NULL,
 PRIMARY KEY(board_id,user_id,task_id),
 FOREIGN KEY(board_id,user_id) REFERENCES board_members ON DELETE CASCADE,
 FOREIGN KEY(task_id,board_id) REFERENCES placements(task_id,board_id) ON DELETE CASCADE)""")
    op.execute("""CREATE FUNCTION bump_read_revision() RETURNS trigger LANGUAGE plpgsql AS $$
 BEGIN
 INSERT INTO revisions(user_id,version) VALUES(NEW.user_id,1)
 ON CONFLICT (user_id) DO UPDATE SET version=revisions.version+1;
 RETURN NULL;
 END $$""")
    op.execute("""CREATE TRIGGER revision AFTER INSERT OR UPDATE ON card_reads
 FOR EACH ROW EXECUTE FUNCTION bump_read_revision()""")
    op.execute("""CREATE VIEW card_activity AS
 SELECT m.user_id,m.board_id,p.task_id,
 count(*) FILTER(WHERE e.kind='task') AS new_tasks,
 count(*) FILTER(WHERE e.kind='comment') AS new_comments,
 count(*) FILTER(WHERE e.kind='file') AS new_files,max(e.at) AS latest_activity
 FROM board_members m JOIN placements p USING(board_id)
 LEFT JOIN card_reads r USING(board_id,user_id,task_id)
 CROSS JOIN LATERAL (
    SELECT 'task' AS kind,p.added_at AS at WHERE p.added_by<>m.user_id
    UNION ALL
    SELECT 'comment',c.created FROM comments c WHERE c.task_id=p.task_id
      AND c.author_id<>m.user_id AND c.created>p.added_at
    UNION ALL
    SELECT 'file',f.created FROM attachments f WHERE f.task_id=p.task_id
      AND f.uploader<>m.user_id AND f.created>p.added_at
 ) e
 WHERE e.at>greatest(m.seen_through,r.seen_through)
 GROUP BY m.user_id,m.board_id,p.task_id""")


def downgrade() -> None:
    op.execute("DROP VIEW card_activity")
    op.execute("DROP TABLE card_reads")
    op.execute("DROP FUNCTION bump_read_revision()")
