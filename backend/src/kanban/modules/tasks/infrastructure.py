from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.domain import Conflict, Forbidden
from kanban.modules.tasks.domain import Placement, Task, WorkPeriod


class SqlTasksStore:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def board(self, bid: UUID, uid: UUID) -> None:
        if not await self.db.scalar(
            text("""SELECT 1 FROM boards b JOIN board_members m
 ON b.id=m.board_id WHERE b.id=:bid AND m.user_id=:uid FOR UPDATE OF b,m"""),
            dict(bid=bid, uid=uid),
        ):
            raise Forbidden

    async def read(
        self,
        uid: UUID,
        bid: UUID | None = None,
        tid: UUID | None = None,
        inbox: bool = False,
        query: str = "",
        offset: int = 0,
        limit: int | None = None,
        mine: bool = False,
        number: int | None = None,
    ) -> list[Task]:
        rows = await self.db.execute(
            text("""WITH visible AS (
 SELECT p.* FROM placements p JOIN board_members m USING(board_id) WHERE m.user_id=:uid)
 SELECT t.id,t.number,t.creator_id,t.title,t.description,t.version,
 v.id,v.board_id,v.column_id,v.version,t.priority,t.due,t.labels,t.checklist,u.id,u.name,
 (SELECT count(*) FROM attachments a WHERE a.task_id=t.id), t.label_colors,t.start_date,
 v.started_at,v.finished_at
 FROM tasks t
 LEFT JOIN users u ON u.id=t.assignee AND (u.id=:uid OR EXISTS(
 SELECT FROM visible vv JOIN board_members bm USING(board_id)
 WHERE vv.task_id=t.id AND bm.user_id=u.id))
 LEFT JOIN visible v ON v.task_id=t.id
 LEFT JOIN visible here ON here.task_id=t.id AND here.board_id=:bid
 WHERE (CAST(:tid AS uuid) IS NULL OR t.id=:tid)
 AND (CAST(:bid AS uuid) IS NULL OR here.id IS NOT NULL)
 AND (v.id IS NOT NULL OR (t.creator_id=:uid
 AND NOT EXISTS(SELECT FROM placements p WHERE p.task_id=t.id)))
 AND (NOT :mine OR t.assignee=:uid)
 AND (NOT :inbox OR v.id IS NULL)
 AND (CAST(:number AS bigint) IS NULL OR t.number=:number)
 AND strpos(lower(t.title||' '||t.description),lower(:query))>0
 ORDER BY here.position,t.created DESC,t.id"""),
            dict(uid=uid, bid=bid, tid=tid, inbox=inbox, query=query, mine=mine, number=number),
        )
        tasks: dict[UUID, Task] = {}
        for row in rows:
            task = tasks.setdefault(
                row[0],
                Task(
                    row[0],
                    row[1],
                    row[2],
                    row[3],
                    row[4],
                    row[5],
                    [],
                    row[10],
                    row[11],
                    row[12],
                    row[13],
                    row[14],
                    row[15],
                    row[16],
                    row[17],
                    row[18],
                ),
            )
            if row[6]:
                task.placements.append(Placement(row[6], row[7], row[8], row[9], row[19], row[20]))
        return list(tasks.values())[offset : None if limit is None else offset + limit]

    async def get(self, uid: UUID, tid: UUID) -> Task | None:
        await self.db.execute(text("SELECT id FROM tasks WHERE id=:tid FOR UPDATE"), dict(tid=tid))
        return next(iter(await self.read(uid, tid=tid)), None)

    async def backlog_id(self, bid: UUID) -> UUID | None:
        result: UUID | None = await self.db.scalar(
            text("SELECT id FROM columns WHERE board_id=:bid AND backlog"), dict(bid=bid)
        )
        return result

    async def clear_due(self, tid: UUID) -> None:
        await self.db.execute(
            text(
                "UPDATE tasks SET start_date=NULL,due=NULL,version=version+1 "
                "WHERE id=:tid AND due IS NOT NULL"
            ),
            dict(tid=tid),
        )

    async def add_label(self, uid: UUID, bid: UUID | None, name: str, color: str) -> None:
        await self.db.execute(
            text("""INSERT INTO label_catalog(board_id,user_id,name,color)
 VALUES(:bid,:uid,:name,:color) ON CONFLICT DO NOTHING"""),
            dict(bid=bid, uid=uid if bid is None else None, name=name, color=color),
        )

    async def labels(self, uid: UUID, bid: UUID | None) -> dict[str, str | None]:
        rows = await self.db.execute(
            text("""SELECT name,color FROM label_catalog
 WHERE board_id=:bid OR (CAST(:bid AS uuid) IS NULL AND user_id=:uid) ORDER BY name"""),
            dict(uid=uid, bid=bid),
        )
        return {r.name: r.color for r in rows}

    async def _remember_labels(self, tid: UUID) -> None:
        await self.db.execute(
            text("""INSERT INTO label_catalog(board_id,user_id,name,color)
 SELECT p.board_id,CASE WHEN p.board_id IS NULL THEN t.creator_id END,l.name,t.label_colors->>l.name
 FROM tasks t LEFT JOIN placements p ON p.task_id=t.id
 CROSS JOIN LATERAL unnest(t.labels) l(name) WHERE t.id=:tid
 ORDER BY p.board_id,l.name ON CONFLICT DO NOTHING"""),
            dict(tid=tid),
        )

    async def create(self, uid: UUID, title: str) -> UUID:
        value: UUID = (
            await self.db.execute(
                text("""INSERT INTO tasks(creator_id,title)
 VALUES(:uid,:title) RETURNING id"""),
                dict(uid=uid, title=title),
            )
        ).scalar_one()
        return value

    async def _work_period(self, tid: UUID, bid: UUID, cid: UUID) -> WorkPeriod:
        row = (
            await self.db.execute(
                text("""SELECT c.title,c.completed,c.backlog,p.column_id,p.started_at,p.finished_at
 FROM columns c LEFT JOIN placements p ON p.task_id=:tid AND p.board_id=c.board_id
 WHERE c.board_id=:bid AND c.id=:cid"""),
                dict(tid=tid, bid=bid, cid=cid),
            )
        ).first()
        if not row:
            raise Conflict
        period = WorkPeriod(row.started_at, row.finished_at)
        if row.column_id == cid:
            return period
        return period.enter(row.title, row.completed, row.backlog, datetime.now(UTC))

    async def attach(self, tid: UUID, bid: UUID, cid: UUID, uid: UUID) -> None:
        period = await self._work_period(tid, bid, cid)
        result = await self.db.scalar(
            text("""INSERT INTO placements(task_id,board_id,column_id,added_by,
 started_at,finished_at,position)
 SELECT :tid,:bid,:cid,:uid,:started,:finished,coalesce((SELECT max(position) FROM placements
 WHERE column_id=:cid),0)+1024 FROM columns WHERE board_id=:bid AND id=:cid
 ON CONFLICT DO NOTHING RETURNING id"""),
            dict(
                bid=bid, cid=cid, tid=tid, uid=uid, started=period.started, finished=period.finished
            ),
        )
        if not result:
            raise Conflict

        await self._remember_labels(tid)

    async def edit(
        self,
        tid: UUID,
        title: str,
        description: str,
        version: int,
        properties: str | None,
        uid: UUID,
    ) -> None:
        if properties:
            result = await self.db.scalar(
                text("""WITH props AS (SELECT CAST(:attrs AS jsonb) val)
 UPDATE tasks SET priority=val->>'priority',due=(val->>'due')::date,
 start_date=CASE WHEN val ? 'start_date' THEN (val->>'start_date')::date
 WHEN tasks.start_date <= (val->>'due')::date THEN tasks.start_date END,
 label_colors=coalesce((SELECT jsonb_object_agg(k,v) FROM jsonb_each_text(
 tasks.label_colors || coalesce(val->'label_colors','{}'::jsonb)) e(k,v)
 WHERE (val->'labels') ? k),'{}'::jsonb),
 labels=ARRAY(SELECT jsonb_array_elements_text(val->'labels')),checklist=val->'checklist',
 assigned_by=CASE WHEN val->>'assignee'='keep' THEN assigned_by
 WHEN val->>'assignee' IN ('',CAST(CAST(:uid AS uuid) AS text)) THEN NULL
 WHEN assignee IS DISTINCT FROM (val->>'assignee')::uuid THEN :uid ELSE assigned_by END,
 assignee=CASE WHEN val->>'assignee'='keep' THEN assignee
 ELSE nullif(val->>'assignee','')::uuid END
 FROM props WHERE tasks.id=:tid AND CASE
 WHEN val->>'assignee' IN ('keep','') THEN true ELSE EXISTS(
 SELECT FROM placements p JOIN board_members a USING(board_id)
 JOIN board_members b USING(board_id) WHERE p.task_id=:tid AND a.user_id=:uid
 AND b.user_id::text=val->>'assignee') END RETURNING tasks.id"""),
                dict(attrs=properties, uid=uid, tid=tid),
            )
            if not result:
                raise Forbidden
        if not await self.db.scalar(
            text("""UPDATE tasks SET title=:title,description=:body,
 version=version+1 WHERE id=:tid AND version=:v RETURNING id"""),
            dict(tid=tid, title=title, body=description, v=version),
        ):
            raise Conflict

        if properties:
            await self._remember_labels(tid)

    async def remove(self, tid: UUID) -> None:
        await self.db.execute(text("DELETE FROM tasks WHERE id=:tid"), dict(tid=tid))

    async def detach(self, tid: UUID, bid: UUID) -> None:
        if not await self.db.scalar(
            text("""DELETE FROM placements
 WHERE task_id=:tid AND board_id=:bid RETURNING id"""),
            dict(tid=tid, bid=bid),
        ):
            raise Conflict

    async def move(
        self, tid: UUID, bid: UUID, cid: UUID, version: int, before: UUID | None
    ) -> None:
        period = await self._work_period(tid, bid, cid)
        rows = (
            await self.db.execute(
                text("""SELECT id,position FROM placements
 WHERE column_id=:cid AND task_id<>:tid ORDER BY position,id"""),
                dict(cid=cid, tid=tid),
            )
        ).all()
        index = len(rows)
        if before:
            index = next((i for i, row in enumerate(rows) if row.id == before), -1)
            if index < 0:
                raise Conflict
        low = rows[index - 1].position if index else 0
        high = rows[index].position if index < len(rows) else low + 2048
        if high - low <= 1:
            await self.db.execute(
                text("UPDATE placements SET position=:pos WHERE id=:pid"),
                [dict(pos=i * 1024, pid=row.id) for i, row in enumerate(rows, 1)],
            )
            low, high = index * 1024, (index + 1) * 1024
        result = await self.db.scalar(
            text("""UPDATE placements SET position=:pos,column_id=:cid,
 started_at=:started,finished_at=:finished,
 version=version+1 WHERE task_id=:tid AND board_id=:bid AND version=:v RETURNING id"""),
            dict(
                pos=(low + high) // 2,
                cid=cid,
                bid=bid,
                tid=tid,
                v=version,
                started=period.started,
                finished=period.finished,
            ),
        )
        if not result:
            raise Conflict
