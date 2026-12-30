from alembic import op

revision = "0014"
down_revision = "0013"


def upgrade() -> None:
    op.execute("ALTER TABLE tasks ADD COLUMN label_colors jsonb NOT NULL DEFAULT '{}'::jsonb")
    op.execute("""CREATE TABLE label_catalog(
 board_id uuid REFERENCES boards ON DELETE CASCADE,
 user_id uuid REFERENCES users ON DELETE CASCADE,
 name text NOT NULL, color text CHECK(color ~ '^#[0-9a-fA-F]{6}$'),
 CHECK(num_nonnulls(board_id,user_id)=1),
 UNIQUE NULLS NOT DISTINCT(board_id,user_id,name))""")
    op.execute("""INSERT INTO label_catalog(board_id,user_id,name)
 SELECT DISTINCT p.board_id,CASE WHEN p.board_id IS NULL THEN t.creator_id END,l.name
 FROM tasks t LEFT JOIN placements p ON p.task_id=t.id
 CROSS JOIN LATERAL unnest(t.labels) l(name)""")


def downgrade() -> None:
    op.execute("DROP TABLE label_catalog")
    op.execute("ALTER TABLE tasks DROP COLUMN label_colors")
