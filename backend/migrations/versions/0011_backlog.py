from alembic import op

revision = "0011"
down_revision = "0010"


def upgrade() -> None:
    op.execute("ALTER TABLE columns ADD COLUMN backlog boolean NOT NULL DEFAULT false")
    op.execute("CREATE UNIQUE INDEX one_backlog ON columns(board_id) WHERE backlog")
    op.execute(
        "ALTER TABLE columns ADD CONSTRAINT backlog_open CHECK (NOT (backlog AND completed))"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE columns DROP COLUMN backlog")
