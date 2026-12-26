from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.execute("""CREATE TABLE tasks(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(), number bigint GENERATED ALWAYS AS IDENTITY UNIQUE,
 creator_id uuid NOT NULL REFERENCES users,title text NOT NULL,
 description text NOT NULL DEFAULT '',version int NOT NULL DEFAULT 1,
 created timestamptz NOT NULL DEFAULT now())""")
    op.execute("""CREATE TABLE placements(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),task_id uuid NOT NULL REFERENCES tasks
 ON DELETE CASCADE,board_id uuid NOT NULL,column_id uuid NOT NULL,
 position bigint NOT NULL,version int NOT NULL DEFAULT 1,UNIQUE(task_id,board_id),
 FOREIGN KEY (board_id,column_id) REFERENCES columns(board_id,id) ON DELETE CASCADE)""")
    op.execute("""CREATE INDEX placement_order ON placements(column_id,position)""")


def downgrade() -> None:
    op.execute("""DROP TABLE placements""")
    op.execute("""DROP TABLE tasks""")
