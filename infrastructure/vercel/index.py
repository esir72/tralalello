"""Single ASGI entry point for REST and stateless Streamable HTTP."""

import os
from contextlib import asynccontextmanager

import httpx
from sqlalchemy.engine import make_url
from starlette.applications import Starlette
from starlette.routing import Mount, Route

from kanban.bootstrap.config import Settings
from kanban.main import create_app

os.environ.setdefault("PUBLIC_HOST", os.environ["VERCEL_PROJECT_PRODUCTION_URL"])
import mcp_server

url = make_url(os.environ["KANBAN_DSN"])
api = create_app(
    Settings(
        db_host=url.host,
        db_name=url.database,
        db_user=url.username,
        db_password=url.password,
        db_tls=True,
        secure_cookie=True,
        use_blob=True,
    )
)
mcp_server.remote = True
mcp_server.transport = httpx.ASGITransport(app=api)
mcp_server.base = "https://internal/api/v1"
mcp = mcp_server.server.streamable_http_app()


@asynccontextmanager
async def lifespan(app):
    async with api.router.lifespan_context(api), mcp.router.lifespan_context(mcp):
        yield


app = Starlette(
    routes=[Route("/mcp", endpoint=mcp_server.RequireToken(mcp)), Mount("/", app=api)],
    lifespan=lifespan,
)
