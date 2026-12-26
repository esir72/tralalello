from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute(
        """CREATE TABLE users(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
email text UNIQUE NOT NULL,
name text NOT NULL, password_hash text NOT NULL)"""
    )
    op.execute(
        """CREATE TABLE sessions(digest text PRIMARY KEY,
user_id uuid REFERENCES users ON DELETE CASCADE NOT NULL,
expires timestamptz NOT NULL DEFAULT now()+ interval '30 days')"""
    )


def downgrade() -> None:
    op.drop_table("sessions")
    op.drop_table("users")
