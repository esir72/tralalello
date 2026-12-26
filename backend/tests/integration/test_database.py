import os

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from kanban.bootstrap.config import Settings
from kanban.bootstrap.container import build_container
from kanban.main import create_app
from kanban.shared.database import SqlAlchemyUnitOfWork
from kanban.shared.uow import UnitOfWork

pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="requires isolated PostgreSQL"),
]


def isolated_settings() -> Settings:
    settings = Settings()
    assert settings.db_name == "kanban_test"
    return settings


async def test_ready_and_request_scopes() -> None:
    settings = isolated_settings()
    app = create_app(settings)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        assert (await client.get("/api/v1/ready")).status_code == 200
        container = app.state.dishka_container
        async with container() as request:
            first = await request.get(AsyncSession)
            assert first is await request.get(AsyncSession)
            engine = await request.get(AsyncEngine)
            uow = await request.get(UnitOfWork)
            async with uow.transaction():
                assert await first.scalar(text("SELECT current_database()")) == "kanban_test"
                assert await first.scalar(text("SELECT current_user")) == "kanban_app"
                assert not await first.scalar(
                    text("SELECT has_schema_privilege('kanban','CREATE')")
                )
                assert not await first.scalar(
                    text("SELECT has_table_privilege('kanban.alembic_version','UPDATE')")
                )
            assert not first.in_transaction()
        async with container() as request:
            assert first is not await request.get(AsyncSession)
            assert engine is await request.get(AsyncEngine)


async def test_transaction_is_atomic() -> None:
    container = build_container(isolated_settings())
    try:
        engine = await container.get(AsyncEngine)
        # Keep a single connection for the lifetime of the temporary table.
        async with engine.connect() as connection, AsyncSession(connection) as session:
            uow = SqlAlchemyUnitOfWork(session)
            async with uow.transaction():
                await session.execute(text("CREATE TEMP TABLE work (id integer PRIMARY KEY)"))
                await session.execute(text("INSERT INTO work VALUES (1)"))
            with pytest.raises(RuntimeError, match="abort"):
                async with uow.transaction():
                    await session.execute(text("INSERT INTO work VALUES (2)"))
                    await session.execute(text("INSERT INTO work VALUES (3)"))
                    assert await session.scalar(text("SELECT count(*) FROM work")) == 3
                    raise RuntimeError("abort")
            assert not session.in_transaction()
            assert (await session.scalars(text("SELECT id FROM work"))).all() == [1]
    finally:
        await container.close()
