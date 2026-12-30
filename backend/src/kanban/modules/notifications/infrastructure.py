from datetime import date
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.domain import User
from kanban.modules.notifications.application import Feed, Notice
from kanban.modules.notifications.domain import Kind, is_review, mentions

# Resolve the link at read time. A shared task can move to another board.
VISIBLE = """
 FROM notifications n
 LEFT JOIN tasks t ON t.id=n.task_id
 LEFT JOIN boards b ON b.id=n.board_id
 LEFT JOIN LATERAL (
 SELECT p.board_id FROM placements p JOIN board_members m USING(board_id)
 WHERE p.task_id=n.task_id AND m.user_id=n.recipient
 AND (n.board_id IS NULL OR n.board_id=p.board_id)
 ORDER BY p.board_id LIMIT 1
 ) link ON true
 JOIN users u ON u.id=n.actor
 LEFT JOIN comments c ON c.id=n.comment_id
 WHERE n.recipient=:uid AND (
 link.board_id IS NOT NULL OR
 (n.task_id IS NULL AND EXISTS (SELECT FROM board_members
 WHERE board_id=n.board_id AND user_id=n.recipient)) OR
 (n.board_id IS NULL AND t.creator_id=n.recipient AND NOT EXISTS
 (SELECT FROM placements WHERE task_id=t.id)))
"""


class SqlNoticeStore:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def feed(self, uid: UUID, limit: int) -> Feed:
        rows = (
            await self.db.execute(
                text(
                    """
 SELECT n.id,n.kind,u.name,n.created,n.seen,coalesce(link.board_id,n.board_id),
 n.task_id,n.comment_id,coalesce(t.title,b.title),t.number,left(c.message,180),
 count(*) FILTER(WHERE NOT n.seen) OVER()
 """
                    + VISIBLE
                    + " ORDER BY n.created DESC,n.id DESC LIMIT :limit"
                ),
                dict(uid=uid, limit=limit + 1),
            )
        ).all()
        return Feed(
            [Notice(r[0], Kind(r[1]), *r[2:-1]) for r in rows[:limit]],
            rows[0][-1] if rows else 0,
            len(rows) > limit,
        )

    async def read(self, uid: UUID, nid: UUID | None) -> None:
        await self.db.execute(
            text(
                """
 UPDATE notifications SET seen=true WHERE id IN (SELECT n.id """
                + VISIBLE
                + """
 AND NOT n.seen AND (CAST(:nid AS uuid) IS NULL OR n.id=:nid))"""
            ),
            dict(uid=uid, nid=nid),
        )


class SqlNotifications:
    def __init__(self, session: AsyncSession, user: User):
        self.db = session
        self.actor = user.id

    async def _send(
        self,
        recipient: UUID | None,
        kind: Kind,
        tid: UUID | None = None,
        bid: UUID | None = None,
        comment: UUID | None = None,
    ) -> None:
        if recipient is None or recipient == self.actor:
            return
        await self.db.execute(
            text("""
 INSERT INTO notifications(recipient,actor,kind,task_id,board_id,comment_id)
 SELECT :recipient,:actor,:kind,:tid,:bid,:comment
 WHERE CAST(:tid AS uuid) IS NULL OR EXISTS(
 SELECT FROM placements p JOIN board_members m USING(board_id)
 WHERE p.task_id=:tid AND m.user_id=:recipient
 AND (CAST(:bid AS uuid) IS NULL OR p.board_id=:bid))"""),
            dict(
                actor=self.actor,
                recipient=recipient,
                kind=kind.value,
                tid=tid,
                bid=bid,
                comment=comment,
            ),
        )

    async def invited(self, bid: UUID, recipient: UUID) -> None:
        await self._send(recipient, Kind.INVITE, bid=bid)

    async def edited(self, tid: UUID, previous: UUID | None, due: date | None) -> None:
        person, deadline, assigner = (
            await self.db.execute(
                text("SELECT assignee,due,assigned_by FROM tasks WHERE id=:tid"), dict(tid=tid)
            )
        ).one()
        if person != previous and assigner == self.actor:
            await self._send(person, Kind.ASSIGNED, tid)
        elif deadline != due:
            await self._send(person, Kind.DUE, tid)

    async def moved(self, tid: UUID, bid: UUID, cid: UUID) -> None:
        title, owner = (
            await self.db.execute(
                text("""
 SELECT c.title,coalesce(t.assigned_by,t.creator_id) FROM columns c
 JOIN tasks t ON t.id=:tid WHERE c.id=:cid AND c.board_id=:bid"""),
                dict(tid=tid, bid=bid, cid=cid),
            )
        ).one()
        if is_review(title):
            await self._send(owner, Kind.REVIEW, tid, bid)

    async def commented(self, tid: UUID, comment: UUID, message: str) -> None:
        owner, assignee = (
            await self.db.execute(
                text("""
 SELECT coalesce(assigned_by,creator_id),assignee FROM tasks WHERE id=:tid"""),
                dict(tid=tid),
            )
        ).one()
        targets: dict[UUID, Kind] = {owner: Kind.COMMENT}
        if self.actor == owner and assignee:
            targets[assignee] = Kind.REPLY
        if "@" in message:
            rows = await self.db.execute(
                text("""
 SELECT DISTINCT u.id,u.name FROM placements p
 JOIN board_members a USING(board_id) JOIN board_members m USING(board_id)
 JOIN users u ON u.id=m.user_id WHERE a.user_id=:actor AND p.task_id=:tid"""),
                dict(tid=tid, actor=self.actor),
            )
            for person in mentions(message, [(r.id, r.name) for r in rows]):
                targets[person] = Kind.MENTION
        for recipient, kind in targets.items():
            await self._send(recipient, kind, tid, comment=comment)
