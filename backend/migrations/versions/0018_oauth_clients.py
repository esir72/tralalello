"""Bind codes to the native callback and grants to their OAuth client."""

from alembic import op

revision = "0018"
down_revision = "0017"


def upgrade() -> None:
    # Versions through 0017 only allowed the fixed ChatGPT client and callback.
    op.execute("""ALTER TABLE oauth_codes
 ADD COLUMN client_id text NOT NULL DEFAULT 'https://chatgpt.com/oauth/client.json',
 ADD COLUMN redirect_uri text NOT NULL
 DEFAULT 'https://chatgpt.com/connector_platform_oauth_redirect'""")
    op.execute("ALTER TABLE api_tokens ADD COLUMN client_id text")
    op.execute("""UPDATE api_tokens SET client_id='https://chatgpt.com/oauth/client.json'
 WHERE resource IS NOT NULL""")


def downgrade() -> None:
    op.execute(
        """DELETE FROM api_tokens WHERE client_id='https://chatgpt.com/oauth/codex/client.json'"""
    )
    op.execute(
        """DELETE FROM oauth_codes WHERE client_id='https://chatgpt.com/oauth/codex/client.json'"""
    )
    op.execute("ALTER TABLE api_tokens DROP COLUMN client_id")
    op.execute("ALTER TABLE oauth_codes DROP COLUMN client_id, DROP COLUMN redirect_uri")
