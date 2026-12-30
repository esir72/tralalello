from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.comments.domain import Comment


class SqlCommentsStore:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def list_for(self, tid: UUID) -> list[Comment]:
        rows = await self.db.execute(
            text("""SELECT c.id,u.name,c.message,c.created
 FROM comments c JOIN users u ON u.id=c.author_id WHERE task_id=:tid
 ORDER BY created,c.id"""),
            dict(tid=tid),
        )
        return [Comment(*r) for r in rows]

    async def add(self, tid: UUID, uid: UUID, message: str) -> UUID:
        result = await self.db.execute(
            text("""INSERT INTO comments(task_id,author_id,message)
 VALUES(:tid,:uid,:message) RETURNING id"""),
            dict(tid=tid, uid=uid, message=message),
        )
        cid: UUID = result.scalar_one()
        return cid
