import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from dishka.integrations.fastapi import FromDishka, inject, setup_dishka
from fastapi import Depends, FastAPI
from fastapi.security import HTTPBearer
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.bootstrap.config import Settings
from kanban.bootstrap.container import build_container
from kanban.bootstrap.http import ErrorResponse, configure_http
from kanban.modules.attachments.presentation import router as file_router
from kanban.modules.attachments.providers import collect
from kanban.modules.boards.presentation import router as boards_router
from kanban.modules.comments.presentation import router as comments_router
from kanban.modules.identity.presentation import router as auth_router
from kanban.modules.inbox.presentation import router as inbox_router
from kanban.modules.integrations.oauth.presentation import router as oauth_router
from kanban.modules.integrations.presentation import router as integrations_router
from kanban.modules.notifications.presentation import router as notifications_router
from kanban.modules.tasks.presentation import router as tasks_router
from kanban.realtime import mount
from kanban.shared.errors import Unavailable


def create_app(settings: Settings | None = None) -> FastAPI:
    container = build_container(settings or Settings())

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        cleanup = asyncio.create_task(collect(container))
        try:
            yield
        finally:
            cleanup.cancel()
            await asyncio.gather(cleanup, return_exceptions=True)
            await container.close()

    app = FastAPI(
        title="Тралалелло",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    setup_dishka(container, app)
    configure_http(app)
    mount(app, container)
    app.include_router(oauth_router)
    app.include_router(comments_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(notifications_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(auth_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(integrations_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(inbox_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(file_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(tasks_router, dependencies=[Depends(HTTPBearer(auto_error=False))])
    app.include_router(boards_router, dependencies=[Depends(HTTPBearer(auto_error=False))])

    @app.get("/api/v1/health", tags=["system"])
    async def health() -> dict[str, str]:
        """Report HTTP process liveness."""
        return {"status": "ok"}

    @app.get("/api/v1/ready", tags=["system"], responses={503: {"model": ErrorResponse}})
    @inject
    async def ready(session: FromDishka[AsyncSession]) -> dict[str, str]:
        """Verify that the API can query PostgreSQL."""
        try:
            await session.execute(text("SELECT 1"))
        except Exception as exc:
            structlog.get_logger().warning(
                "database_unavailable", exception_type=type(exc).__name__
            )
            raise Unavailable from exc
        return {"status": "ok"}

    return app
