"""Provision an empty dedicated Neon project, then run Alembic over TLS."""

import asyncio
import os
import secrets
import shutil
import ssl
import subprocess
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import dotenv_values
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

root = Path(__file__).resolve().parents[1]


def upgrade(connection):
    config = Config(str(root / "backend/alembic.ini"))
    config.attributes["connection"] = connection
    command.upgrade(config, "head")


async def main():
    automated = "MIGRATION_DSN" in os.environ
    dsn_value = (
        os.environ["MIGRATION_DSN"]
        if automated
        else dotenv_values(root / ".local/.env.vercel.production")["DATABASE_URL_UNPOOLED"]
    )
    url = make_url(dsn_value).set(drivername="postgresql+asyncpg", query={})
    engine = create_async_engine(
        url, hide_parameters=True, connect_args={"ssl": ssl.create_default_context()}
    )
    try:
        async with engine.begin() as conn:
            if automated:
                if not await conn.scalar(text("SELECT to_regclass('kanban.alembic_version')")):
                    raise RuntimeError("Initialize the target database first")
            else:
                await conn.execute(text("CREATE SCHEMA IF NOT EXISTS kanban"))
            if not await conn.scalar(
                text("SELECT 1 FROM pg_roles WHERE rolname='kanban_app'")
            ):
                if automated:
                    raise RuntimeError("Missing application role")
                password = secrets.token_hex(32)
                await conn.exec_driver_sql(
                    f"CREATE ROLE kanban_app LOGIN PASSWORD '{password}'"
                )
                await conn.execute(
                    text("ALTER ROLE kanban_app SET search_path = kanban")
                )
                dsn = url.set(username="kanban_app", password=password)
                await asyncio.to_thread(
                    subprocess.run,
                    [
                        shutil.which("vercel.cmd") or "vercel",
                        "env",
                        "add",
                        "KANBAN_DSN",
                        "production",
                        "--sensitive",
                        "--yes",
                    ],
                    input=dsn.render_as_string(hide_password=False),
                    text=True,
                    check=True,
                    cwd=root / ".local/tralalello",
                )
            await conn.execute(text("SET LOCAL search_path = kanban"))
            await conn.run_sync(upgrade)
            print(
                "Migration",
                await conn.scalar(text("SELECT version_num FROM alembic_version")),
            )
    finally:
        await engine.dispose()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:
        print(type(exc).__name__, getattr(exc, "sqlstate", None))
        raise SystemExit(1) from None
