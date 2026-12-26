from argon2 import PasswordHasher
from dishka import Provider, Scope, provide
from fastapi import Request

from kanban.modules.identity.application import (
    CurrentUser,
    IdentityStore,
    Login,
    Logout,
    Register,
    Rename,
)
from kanban.modules.identity.domain import Unauthorized, User
from kanban.modules.identity.infrastructure import SqlIdentityStore


class Features(Provider):
    scope = Scope.REQUEST
    store = provide(SqlIdentityStore, provides=IdentityStore)

    @provide(scope=Scope.APP)
    def hasher(self) -> PasswordHasher:
        return PasswordHasher()

    @provide
    async def user(self, request: Request, action: CurrentUser) -> User:
        token = request.cookies.get("session")
        if not token:
            raise Unauthorized
        return await action.execute(token)


def features() -> Features:
    p = Features()
    for cls in (Register, Login, Logout, Rename, CurrentUser):
        p.provide(cls, scope=Scope.REQUEST)
    return p
