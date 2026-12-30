from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.shared.uow import UnitOfWork

CLIENT = "https://chatgpt.com/oauth/client.json"
CALLBACK = "https://chatgpt.com/connector_platform_oauth_redirect"
SCOPE = "mcp"
LIFETIME = 3600


@dataclass(frozen=True)
class Tokens:
    access: str
    refresh: str


class Grants(Protocol):
    async def authorize(self, uid: UUID, challenge: str, resource: str) -> str: ...
    async def redeem(self, code: str, verifier: str, resource: str) -> Tokens | None: ...
    async def rotate(self, refresh: str, resource: str) -> Tokens | None: ...


class Authorize:
    def __init__(self, store: Grants, uow: UnitOfWork, user: User):
        self.store, self.uow, self.user = store, uow, user

    async def execute(self, challenge: str, resource: str) -> str:
        async with self.uow.transaction():
            return await self.store.authorize(self.user.id, challenge, resource)


class Exchange:
    def __init__(self, store: Grants, uow: UnitOfWork):
        self.store, self.uow = store, uow

    async def execute(self, resource: str, value: str, verifier: str | None) -> Tokens | None:
        async with self.uow.transaction():
            if verifier is None:
                return await self.store.rotate(value, resource)
            return await self.store.redeem(value, verifier, resource)
