import re
from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import Conflict, User
from kanban.modules.notifications.application import Notifications
from kanban.modules.tasks.domain import Task, TaskAccessPolicy
from kanban.shared.uow import UnitOfWork


class TasksStore(Protocol):
    async def add_label(self, uid: UUID, bid: UUID | None, name: str, color: str) -> None: ...
    async def labels(self, uid: UUID, bid: UUID | None) -> dict[str, str | None]: ...
    async def board(self, bid: UUID, uid: UUID) -> None: ...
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
    ) -> list[Task]: ...
    async def get(self, uid: UUID, tid: UUID) -> Task | None: ...
    async def backlog_id(self, bid: UUID) -> UUID | None: ...
    async def clear_due(self, tid: UUID) -> None: ...
    async def create(self, uid: UUID, title: str) -> UUID: ...
    async def attach(self, tid: UUID, bid: UUID, cid: UUID, uid: UUID) -> None: ...
    async def edit(
        self,
        tid: UUID,
        title: str,
        description: str,
        version: int,
        properties: str | None,
        uid: UUID,
    ) -> None: ...
    async def remove(self, tid: UUID) -> None: ...
    async def detach(self, tid: UUID, bid: UUID) -> None: ...
    async def move(
        self, tid: UUID, bid: UUID, cid: UUID, version: int, before: UUID | None
    ) -> None: ...


class Action:
    def __init__(self, notices: Notifications, store: TasksStore, uow: UnitOfWork, user: User):
        self.store = store
        self.uow = uow
        self.uid = user.id
        self.notices = notices

    async def clear_backlog_due(self, task: Task, bid: UUID, cid: UUID) -> None:
        if task.due is not None and await self.store.backlog_id(bid) == cid:
            await self.store.clear_due(task.id)
            await self.notices.edited(task.id, task.assignee, task.due)

    async def save_details(
        self, before: Task, title: str, description: str, version: int, properties: str | None
    ) -> None:
        await self.store.edit(before.id, title, description, version, properties, self.uid)
        if properties:
            await self.notices.edited(before.id, before.assignee, before.due)


class BoardTasks(Action):
    async def execute(self, bid: UUID) -> list[Task]:
        await self.store.board(bid, self.uid)
        return await self.store.read(self.uid, bid)


class GetTask(Action):
    async def execute(self, tid: UUID) -> Task:
        return TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)


class CreateTask(Action):
    async def execute(
        self, bid: UUID, title: str, cid: UUID, description: str = "", properties: str | None = None
    ) -> UUID:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            tid = await self.store.create(self.uid, title)
            await self.store.attach(tid, bid, cid, self.uid)
            if description or properties:
                await self.store.edit(tid, title, description, 1, properties, self.uid)
                if properties:
                    await self.notices.edited(tid, None, None)
            return tid


class EditTask(Action):
    async def execute(
        self, tid: UUID, title: str, description: str, version: int, properties: str | None
    ) -> None:
        async with self.uow.transaction():
            before = TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.save_details(before, title, description, version, properties)


class DeleteTask(Action):
    async def execute(self, tid: UUID) -> None:
        async with self.uow.transaction():
            TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid, delete=True)
            await self.store.remove(tid)


class AttachTask(Action):
    async def execute(self, tid: UUID, bid: UUID, cid: UUID) -> None:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            task = TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.store.attach(tid, bid, cid, self.uid)
            await self.clear_backlog_due(task, bid, cid)


class DetachTask(Action):
    async def execute(self, tid: UUID, bid: UUID) -> None:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.store.detach(tid, bid)


class MoveTask(Action):
    async def execute(
        self, tid: UUID, bid: UUID, cid: UUID, version: int, before: UUID | None
    ) -> None:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            task = TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.store.move(tid, bid, cid, version, before)
            if any(p.board_id == bid and p.column_id != cid for p in task.placements):
                await self.clear_backlog_due(task, bid, cid)
                await self.notices.moved(tid, bid, cid)


class PlanTask(Action):
    async def execute(
        self,
        tid: UUID,
        bid: UUID,
        cid: UUID,
        placement_version: int,
        title: str,
        description: str,
        version: int,
        properties: str,
    ) -> None:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            task = TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            backlog = await self.store.backlog_id(bid)
            if (
                not backlog
                or cid == backlog
                or not any(p.board_id == bid and p.column_id == backlog for p in task.placements)
            ):
                raise Conflict
            await self.store.move(tid, bid, cid, placement_version, None)
            await self.save_details(task, title, description, version, properties)
            await self.notices.moved(tid, bid, cid)


class SearchTasks(Action):
    async def execute(self, q: str, offset: int, limit: int) -> list[Task]:
        term = q.strip()
        if match := re.fullmatch(r"[#№]?\s*([0-9]+)", term):
            number = int(match[1])
            if not 0 < number < 2**63:
                return []
            return await self.store.read(self.uid, number=number, offset=offset, limit=limit)
        return await self.store.read(self.uid, query=term, offset=offset, limit=limit)


class MyTasks(Action):
    async def execute(
        self,
    ) -> list[Task]:
        return await self.store.read(self.uid, mine=True)


class CreateLabel(Action):
    async def execute(self, bid: UUID | None, name: str, color: str) -> dict[str, str | None]:
        async with self.uow.transaction():
            if bid is not None:
                await self.store.board(bid, self.uid)
            await self.store.add_label(self.uid, bid, name, color)
            return await self.store.labels(self.uid, bid)


class ListLabels(Action):
    async def execute(self, bid: UUID | None) -> dict[str, str | None]:
        if bid is not None:
            await self.store.board(bid, self.uid)
        return await self.store.labels(self.uid, bid)
