from alembic import op

revision = "0007"
down_revision = "0006"


def upgrade() -> None:
    op.execute("""CREATE TABLE api_tokens(
 id uuid PRIMARY KEY DEFAULT gen_random_uuid(),user_id uuid NOT NULL REFERENCES users
 ON DELETE CASCADE,name text NOT NULL,digest text UNIQUE NOT NULL,
 created timestamptz NOT NULL DEFAULT now())""")


def downgrade() -> None:
    op.execute("""DROP TABLE api_tokens""")
