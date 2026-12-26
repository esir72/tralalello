from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import Unauthorized, User
from kanban.shared.uow import UnitOfWork


class IdentityStore(Protocol):
    async def create(self, name: str, email: str, password: str) -> UUID: ...
    async def verify(self, email: str, password: str) -> UUID: ...
    async def issue(self, user: UUID) -> str: ...
    async def resolve(self, token: str) -> User | None: ...
    async def revoke(self, token: str) -> None: ...
    async def rename(self, user: UUID, name: str) -> None: ...


class IdentityAction:
    def __init__(self, store: IdentityStore, uow: UnitOfWork):
        self.store = store
        self.uow = uow


class Register(IdentityAction):
    async def execute(self, name: str, email: str, password: str) -> str:
        async with self.uow.transaction():
            return await self.store.issue(await self.store.create(name, email.lower(), password))


class Login(IdentityAction):
    async def execute(self, email: str, password: str) -> str:
        async with self.uow.transaction():
            return await self.store.issue(await self.store.verify(email.lower(), password))


class Logout(IdentityAction):
    async def execute(self, token: str) -> None:
        async with self.uow.transaction():
            await self.store.revoke(token)


class Rename(IdentityAction):
    async def execute(self, user: User, name: str) -> None:
        async with self.uow.transaction():
            await self.store.rename(user.id, name)


class CurrentUser(IdentityAction):
    async def execute(self, token: str) -> User:
        user = await self.store.resolve(token)
        if not user:
            raise Unauthorized
        return user
