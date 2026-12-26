from argon2 import PasswordHasher
from dishka import Provider, Scope, provide
from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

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


class Features(Provider):
    scope = Scope.REQUEST
    store = provide(SqlIdentityStore, provides=IdentityStore)

    @provide(scope=Scope.APP)
    def hasher(self) -> PasswordHasher:
        return PasswordHasher()

    @provide
    async def user(self, request: Request, action: CurrentUser, db: AsyncSession) -> User:
        auth = request.headers.get("authorization")
        if auth:
            if request.url.path.startswith("/api/v1/tokens") or (
                "/auth/" in request.url.path and request.method != "GET"
            ):
                raise Forbidden
            scheme, _, value = auth.partition(" ")
            if scheme.lower() != "bearer" or not value:
                raise Unauthorized
            row = (
                await db.execute(
                    text("""SELECT u.id,u.name,u.email FROM users u
 JOIN api_tokens t ON t.user_id=u.id WHERE t.digest=:hash"""),
                    dict(hash=digest(value)),
                )
            ).one_or_none()
            if not row:
                raise Unauthorized
            return User(*row)
        token = request.cookies.get("session")
        if not token:
            raise Unauthorized
        return await action.execute(token)


def features() -> Features:
    p = Features()
    for cls in (Register, Login, Logout, Rename, CurrentUser):
        p.provide(cls, scope=Scope.REQUEST)
    return p
