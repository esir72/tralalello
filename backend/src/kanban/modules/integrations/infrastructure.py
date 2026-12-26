from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.infrastructure import digest
from kanban.modules.integrations.domain import TokenInfo


class SqlIntegrationsStore:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def issue(self, uid: UUID, name: str) -> str:
        token = "sl_" + token_urlsafe(32)
        await self.db.execute(
            text("""INSERT INTO api_tokens(user_id,name,digest)
 VALUES(:uid,:name,:hash)"""),
            dict(uid=uid, name=name, hash=digest(token)),
        )
        return token

    async def tokens(self, uid: UUID) -> list[TokenInfo]:
        rows = await self.db.execute(
            text("""SELECT id,name,created FROM api_tokens
 WHERE user_id=:uid ORDER BY created DESC"""),
            dict(uid=uid),
        )
        return [TokenInfo(*row) for row in rows]

    async def revoke(self, uid: UUID, key: UUID) -> None:
        await self.db.execute(
            text("DELETE FROM api_tokens WHERE user_id=:uid AND id=:key"), dict(uid=uid, key=key)
        )
