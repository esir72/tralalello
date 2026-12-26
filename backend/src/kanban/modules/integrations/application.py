from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.modules.integrations.domain import TokenInfo
from kanban.shared.uow import UnitOfWork


class IntegrationsStore(Protocol):
    async def issue(self, uid: UUID, name: str) -> str: ...
    async def tokens(self, uid: UUID) -> list[TokenInfo]: ...
    async def revoke(self, uid: UUID, key: UUID) -> None: ...


class Action:
    def __init__(self, store: IntegrationsStore, uow: UnitOfWork, user: User):
        self.store = store
        self.uow = uow
        self.uid = user.id


class IssueToken(Action):
    async def execute(self, name: str) -> str:
        async with self.uow.transaction():
            return await self.store.issue(self.uid, name)


class GetTokens(Action):
    async def execute(
        self,
    ) -> list[TokenInfo]:
        return await self.store.tokens(self.uid)


class RevokeToken(Action):
    async def execute(self, key: UUID) -> None:
        async with self.uow.transaction():
            await self.store.revoke(self.uid, key)
