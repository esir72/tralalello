from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.execute("""CREATE TABLE boards(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),title text NOT NULL,
 color text NOT NULL, icon text NOT NULL,created timestamptz NOT NULL DEFAULT now())""")
    op.execute("""CREATE TABLE board_members(
 board_id uuid REFERENCES boards ON DELETE CASCADE,
 user_id uuid REFERENCES users ON DELETE CASCADE,
 owner boolean NOT NULL DEFAULT false,PRIMARY KEY(board_id,user_id))""")
    op.execute("""CREATE UNIQUE INDEX one_owner ON board_members(board_id) WHERE owner""")


def downgrade() -> None:
    op.execute("""DROP TABLE board_members""")
    op.execute("""DROP TABLE boards""")
