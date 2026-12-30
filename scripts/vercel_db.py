"""Provision an empty dedicated Neon project, then run Alembic over TLS."""

import asyncio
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
env = dotenv_values(root / ".local/.env.vercel.production")
url = make_url(env["DATABASE_URL_UNPOOLED"]).set(
    drivername="postgresql+asyncpg", query={}
)


def upgrade(connection):
    config = Config(str(root / "backend/alembic.ini"))
    config.attributes["connection"] = connection
    command.upgrade(config, "head")


async def main():
    engine = create_async_engine(
        url, hide_parameters=True, connect_args={"ssl": ssl.create_default_context()}
    )
    try:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE SCHEMA IF NOT EXISTS kanban"))
            if not await conn.scalar(
                text("SELECT 1 FROM pg_roles WHERE rolname='kanban_app'")
            ):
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
