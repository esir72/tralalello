"""One-time PKCE codes and revocable ChatGPT grants."""

from alembic import op

revision = "0017"
down_revision = "0016"


def upgrade() -> None:
    op.execute("""CREATE TABLE oauth_codes(
 digest text PRIMARY KEY, user_id uuid NOT NULL REFERENCES users ON DELETE CASCADE,
 challenge text NOT NULL, resource text NOT NULL,
 expires timestamptz NOT NULL DEFAULT (now() + interval '2 minutes'))""")
    op.execute("""ALTER TABLE api_tokens
 ADD COLUMN resource text, ADD COLUMN expires timestamptz,
 ADD COLUMN refresh_digest text UNIQUE,
 ADD CONSTRAINT grant_fields CHECK (
 (resource IS NULL AND expires IS NULL AND refresh_digest IS NULL) OR
 (resource IS NOT NULL AND expires IS NOT NULL AND refresh_digest IS NOT NULL))""")
    op.execute("""CREATE TABLE used_refresh_tokens(
 digest text PRIMARY KEY, grant_id uuid NOT NULL REFERENCES api_tokens ON DELETE CASCADE)""")


def downgrade() -> None:
    op.execute("DROP TABLE used_refresh_tokens")
    op.execute("DELETE FROM api_tokens WHERE resource IS NOT NULL")
    op.execute("""ALTER TABLE api_tokens DROP CONSTRAINT grant_fields,
 DROP COLUMN resource, DROP COLUMN expires, DROP COLUMN refresh_digest""")
    op.execute("DROP TABLE oauth_codes")
