from alembic import op

revision = "0013"
down_revision = "0012"


def upgrade() -> None:
    op.execute("""CREATE TABLE board_invites(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
 board_id uuid NOT NULL REFERENCES boards ON DELETE CASCADE,
 digest text UNIQUE NOT NULL, expires timestamptz NOT NULL DEFAULT (now()+interval '7 days'))""")
    op.execute("CREATE INDEX board_invites_active ON board_invites(board_id,expires)")


def downgrade() -> None:
    op.execute("DROP TABLE board_invites")
