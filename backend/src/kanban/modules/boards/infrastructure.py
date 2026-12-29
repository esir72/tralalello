from datetime import datetime
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.boards.domain import (
    Board,
    CardActivity,
    Column,
    ColumnOccupied,
    CreatedLink,
    InvalidInvite,
    Invitation,
    InvitationError,
    InviteLink,
    Member,
)
from kanban.modules.identity.domain import Conflict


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
            text("""SELECT b.id,b.title,b.color,b.icon,m.owner,
 coalesce(sum(a.new_tasks),0)::bigint,coalesce(sum(a.new_comments),0)::bigint,
 coalesce(sum(a.new_files),0)::bigint,max(a.latest_activity)
 FROM board_members m JOIN boards b ON b.id=m.board_id
 LEFT JOIN card_activity a USING(board_id,user_id)
 WHERE m.user_id=:uid GROUP BY b.id,m.owner ORDER BY b.created"""),
            dict(uid=uid),
        )
        return [Board(*row) for row in rows]

    async def activity(self, bid: UUID, uid: UUID) -> list[CardActivity]:
        rows = await self.db.execute(
            text("""SELECT task_id,new_tasks,new_comments,new_files,latest_activity
 FROM card_activity WHERE user_id=:uid AND board_id=:bid ORDER BY latest_activity DESC"""),
            dict(bid=bid, uid=uid),
        )
        return [CardActivity(*row) for row in rows]

    async def mark_seen(self, bid: UUID, uid: UUID, through: datetime, tid: UUID | None) -> None:
        if tid is not None:
            await self.db.execute(
                text("""INSERT INTO card_reads(board_id,user_id,task_id,seen_through)
 SELECT board_id,:uid,task_id,least(:through,now()) FROM placements
 WHERE board_id=:bid AND task_id=:tid
 ON CONFLICT(board_id,user_id,task_id) DO UPDATE SET seen_through=excluded.seen_through
 WHERE card_reads.seen_through<excluded.seen_through"""),
                dict(bid=bid, uid=uid, tid=tid, through=through),
            )
            return
        # Keep events newer than the client's snapshot and ignore stale acknowledgments.
        await self.db.execute(
            text("""UPDATE board_members SET seen_through=least(:through,now())
 WHERE board_id=:bid AND user_id=:uid AND seen_through<least(:through,now())"""),
            dict(bid=bid, uid=uid, through=through),
        )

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

    async def members(self, bid: UUID) -> list[Member]:
        rows = await self.db.execute(
            text("""SELECT id,name,owner FROM board_members
 JOIN users ON user_id=id WHERE board_id=:bid ORDER BY owner DESC,name"""),
            dict(bid=bid),
        )
        return [Member(*r) for r in rows]

    async def invite(self, bid: UUID, email: str) -> UUID:
        res: UUID | None = await self.db.scalar(
            text("""INSERT INTO board_members(board_id,user_id)
 SELECT :bid,id FROM users WHERE email=:email ON CONFLICT DO NOTHING RETURNING user_id"""),
            dict(bid=bid, email=email),
        )
        if not res:
            raise InvitationError
        return res

    async def kick(self, bid: UUID, member: UUID) -> None:
        await self.db.execute(
            text("""DELETE FROM board_members
 WHERE board_id=:bid AND user_id=:member AND NOT owner"""),
            dict(bid=bid, member=member),
        )

    async def lock_board(self, bid: UUID) -> None:
        await self.db.execute(text("SELECT id FROM boards WHERE id=:bid FOR UPDATE"), dict(bid=bid))

    async def columns(self, bid: UUID) -> list[Column]:
        rows = await self.db.execute(
            text("""SELECT id,title,color,completed,position,backlog
 FROM columns WHERE board_id=:bid ORDER BY backlog,position,id"""),
            dict(bid=bid),
        )
        return [Column(*r) for r in rows]

    async def ensure_backlog(self, bid: UUID) -> UUID:
        value: UUID = (
            await self.db.execute(
                text("""
 INSERT INTO columns(board_id,title,color,completed,position,backlog)
 VALUES(:bid,'Бэклог','#5883a5',false,0,true)
 ON CONFLICT (board_id) WHERE backlog DO UPDATE SET backlog=true
 RETURNING id"""),
                dict(bid=bid),
            )
        ).scalar_one()
        return value

    async def column(
        self, bid: UUID, cid: UUID | None, title: str, color: str, completed: bool
    ) -> UUID:
        sql = (
            """INSERT INTO columns(board_id,title,color,completed,position)
 VALUES(:bid,:title,:color,:completed,
 (SELECT coalesce(max(position),0)+1024 FROM columns WHERE board_id=:bid))
 RETURNING id"""
            if not cid
            else """UPDATE columns SET title=:title,color=:color,
 completed=:completed WHERE id=:cid AND board_id=:bid AND NOT backlog RETURNING id"""
        )
        value: UUID | None = await self.db.scalar(
            text(sql), dict(bid=bid, cid=cid, title=title, color=color, completed=completed)
        )
        if not value:
            raise Conflict
        return value

    async def discard(self, bid: UUID, cid: UUID) -> None:
        if await self.db.scalar(
            text("""SELECT 1 FROM placements
 WHERE column_id=:cid AND board_id=:bid LIMIT 1"""),
            dict(bid=bid, cid=cid),
        ):
            raise ColumnOccupied
        await self.db.execute(
            text("DELETE FROM columns WHERE board_id=:bid AND id=:cid"), dict(bid=bid, cid=cid)
        )

    async def reorder(self, bid: UUID, ids: list[UUID]) -> None:
        await self.db.execute(
            text("""UPDATE columns SET position=:pos WHERE board_id=:bid
 AND id=:cid"""),
            [dict(bid=bid, cid=c, pos=i * 1024) for i, c in enumerate(ids, 1)],
        )

    async def create_link(self, bid: UUID) -> CreatedLink:
        code = token_urlsafe(32)
        await self.db.execute(
            text("DELETE FROM board_invites WHERE board_id=:bid AND expires<=now()"), dict(bid=bid)
        )
        row = (
            await self.db.execute(
                text("""INSERT INTO board_invites(board_id,digest)
 VALUES(:bid,:digest) RETURNING id,expires"""),
                dict(bid=bid, digest=sha256(code.encode()).hexdigest()),
            )
        ).one()
        return CreatedLink(InviteLink(*row), code)

    async def links(self, bid: UUID) -> list[InviteLink]:
        rows = await self.db.execute(
            text("""SELECT id,expires FROM board_invites
 WHERE board_id=:bid AND expires>now() ORDER BY expires DESC"""),
            dict(bid=bid),
        )
        return [InviteLink(*r) for r in rows]

    async def revoke_link(self, bid: UUID, lid: UUID) -> None:
        await self.db.execute(
            text("DELETE FROM board_invites WHERE board_id=:bid AND id=:lid"),
            dict(bid=bid, lid=lid),
        )

    async def preview_link(self, code: str, uid: UUID) -> Invitation:
        row = (
            await self.db.execute(
                text("""SELECT b.title, EXISTS(
 SELECT FROM board_members m WHERE m.board_id=b.id AND m.user_id=:uid)
 FROM board_invites i JOIN boards b ON b.id=i.board_id
 WHERE i.digest=:digest AND i.expires>now()"""),
                dict(uid=uid, digest=sha256(code.encode()).hexdigest()),
            )
        ).first()
        if not row:
            raise InvalidInvite
        return Invitation(*row)

    async def accept_link(self, code: str, uid: UUID) -> UUID:
        row = (
            await self.db.execute(
                text("""SELECT id,board_id FROM board_invites
 WHERE digest=:digest AND expires>clock_timestamp() FOR UPDATE"""),
                dict(digest=sha256(code.encode()).hexdigest()),
            )
        ).first()
        if not row:
            raise InvalidInvite
        joined = await self.db.scalar(
            text("""INSERT INTO board_members(board_id,user_id)
 VALUES(:bid,:uid) ON CONFLICT DO NOTHING RETURNING user_id"""),
            dict(bid=row.board_id, uid=uid),
        )
        if joined:
            await self.revoke_link(row.board_id, row.id)
        return UUID(str(row.board_id))
