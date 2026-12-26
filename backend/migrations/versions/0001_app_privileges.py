"""Grant access to future application tables, excluding Alembic's version table."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute("GRANT USAGE ON SCHEMA kanban TO kanban_app")
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA kanban "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO kanban_app"
    )
    op.execute("ALTER DEFAULT PRIVILEGES IN SCHEMA kanban GRANT USAGE ON SEQUENCES TO kanban_app")


def downgrade() -> None:
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA kanban REVOKE USAGE ON SEQUENCES FROM kanban_app"
    )
    op.execute(
        "ALTER DEFAULT PRIVILEGES IN SCHEMA kanban "
        "REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLES FROM kanban_app"
    )
    op.execute("REVOKE USAGE ON SCHEMA kanban FROM kanban_app")
