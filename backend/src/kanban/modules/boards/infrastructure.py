from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.boards.domain import Board


class SqlBoardsStore:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def access(self, bid: UUID, uid: UUID) -> bool | None:
        role: bool | None = await self.db.scalar(
            text("""SELECT owner FROM board_members
 WHERE board_id=:bid AND user_id=:uid FOR UPDATE"""),
            dict(bid=bid, uid=uid),
        )
        return role

    async def boards(self, uid: UUID) -> list[Board]:
        rows = await self.db.execute(
            text("""SELECT id,title,color,icon,owner
 FROM boards JOIN board_members ON board_id=id WHERE user_id=:uid ORDER BY created"""),
            dict(uid=uid),
        )
        return [Board(*row) for row in rows]

    async def create(self, uid: UUID, title: str, color: str, icon: str) -> UUID:
        bid: UUID = (
            await self.db.execute(
                text("""INSERT INTO boards(title,color,icon)
 VALUES(:title,:color,:icon) RETURNING id"""),
                dict(title=title, color=color, icon=icon),
            )
        ).scalar_one()
        await self.db.execute(
            text("""INSERT INTO board_members VALUES(:bid,:uid,true)"""), dict(bid=bid, uid=uid)
        )
        return bid

    async def edit(self, bid: UUID, title: str, color: str, icon: str) -> None:
        await self.db.execute(
            text("""UPDATE boards SET title=:title,color=:color,icon=:icon
 WHERE id=:bid"""),
            dict(bid=bid, title=title, color=color, icon=icon),
        )

    async def remove(self, bid: UUID) -> None:
        await self.db.execute(text("DELETE FROM boards WHERE id=:bid"), dict(bid=bid))
