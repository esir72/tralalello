from argon2 import PasswordHasher
from dishka import Provider, Scope, provide
from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.bootstrap.config import Settings
from kanban.modules.identity.application import (
    CurrentUser,
    IdentityStore,
    Login,
    Logout,
    Register,
    Rename,
)
from kanban.modules.identity.domain import Forbidden, Unauthorized, User
from kanban.modules.identity.infrastructure import SqlIdentityStore, digest

MCP_ROUTES = {
    ("GET", "/auth/me"),
    ("GET", "/boards"),
    ("GET", "/boards/{bid}/columns"),
    ("GET", "/boards/{bid}/tasks"),
    ("POST", "/boards/{bid}/tasks"),
    ("GET", "/inbox"),
    ("POST", "/inbox"),
    ("GET", "/tasks"),
    ("GET", "/tasks/{tid}"),
    ("PATCH", "/tasks/{tid}"),
    ("POST", "/tasks/{tid}/placements/{bid}"),
    ("PATCH", "/tasks/{tid}/placements/{bid}"),
}


class Features(Provider):
    scope = Scope.REQUEST
    store = provide(SqlIdentityStore, provides=IdentityStore)

    @provide(scope=Scope.APP)
    def hasher(self) -> PasswordHasher:
        return PasswordHasher()

    @provide
    async def user(
        self, request: Request, action: CurrentUser, db: AsyncSession, settings: Settings
    ) -> User:
        auth = request.headers.get("authorization")
        if auth:
            if request.url.path.startswith(("/api/v1/tokens", "/api/v1/oauth/")) or (
                "/auth/" in request.url.path and request.method != "GET"
            ):
                raise Forbidden
            scheme, _, value = auth.partition(" ")
            if scheme.lower() != "bearer" or not value:
                raise Unauthorized
            row = (
                await db.execute(
                    text("""SELECT u.id,u.name,u.email,t.resource FROM users u
 JOIN api_tokens t ON t.user_id=u.id WHERE t.digest=:hash AND
 (t.resource IS NULL OR (t.resource=:resource AND t.expires>now()))"""),
                    dict(hash=digest(value), resource=settings.issuer + "/mcp"),
                )
            ).one_or_none()
            if not row:
                raise Unauthorized
            route = request.scope["route"].path.removeprefix("/api/v1")
            if row.resource and (request.method, route) not in MCP_ROUTES:
                raise Forbidden
            return User(row.id, row.name, row.email)
        token = request.cookies.get("session")
        if not token:
            raise Unauthorized
        return await action.execute(token)


def features() -> Features:
    p = Features()
    for cls in (Register, Login, Logout, Rename, CurrentUser):
        p.provide(cls, scope=Scope.REQUEST)
    return p
