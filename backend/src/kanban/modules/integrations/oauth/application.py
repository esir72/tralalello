import re
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.shared.uow import UnitOfWork

CLIENT = "https://chatgpt.com/oauth/client.json"
CODEX = "https://chatgpt.com/oauth/codex/client.json"
CALLBACK = "https://chatgpt.com/connector_platform_oauth_redirect"
SCOPE = "mcp"
LIFETIME = 3600


@dataclass(frozen=True)
class GrantTarget:
    client_id: str
    resource: str

    def accepts(self, redirect: str) -> bool:
        if self.client_id == CLIENT:
            return redirect == CALLBACK
        match = re.fullmatch(
            r"http://(?:127\.0\.0\.1|localhost)(?::([1-9][0-9]{0,4}))?/callback", redirect
        )
        return self.client_id == CODEX and bool(match and int(match[1] or "80") <= 65535)


@dataclass(frozen=True)
class Tokens:
    access: str
    refresh: str


class Grants(Protocol):
    async def authorize(
        self, uid: UUID, challenge: str, target: GrantTarget, redirect: str
    ) -> str: ...
    async def redeem(
        self, code: str, verifier: str, target: GrantTarget, redirect: str
    ) -> Tokens | None: ...
    async def rotate(self, refresh: str, target: GrantTarget) -> Tokens | None: ...


class Authorize:
    def __init__(self, store: Grants, uow: UnitOfWork, user: User):
        self.store, self.uow, self.user = store, uow, user

    async def execute(self, challenge: str, target: GrantTarget, redirect: str) -> str:
        async with self.uow.transaction():
            return await self.store.authorize(self.user.id, challenge, target, redirect)


class Exchange:
    def __init__(self, store: Grants, uow: UnitOfWork):
        self.store, self.uow = store, uow

    async def execute(
        self, target: GrantTarget, value: str, verifier: str | None = None, redirect: str = ""
    ) -> Tokens | None:
        async with self.uow.transaction():
            if verifier is None:
                return await self.store.rotate(value, target)
            return await self.store.redeem(value, verifier, target, redirect)
