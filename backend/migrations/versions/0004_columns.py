from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute("""CREATE TABLE columns(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),board_id uuid NOT NULL
 REFERENCES boards ON DELETE CASCADE,title text NOT NULL,
 color text NOT NULL,completed boolean NOT NULL,position bigint NOT NULL,
 UNIQUE(board_id,id))""")


def downgrade() -> None:
    op.execute("""DROP TABLE columns""")
