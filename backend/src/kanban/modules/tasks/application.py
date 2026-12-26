from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.modules.notifications.application import Notifications
from kanban.modules.tasks.domain import Task, TaskAccessPolicy
from kanban.shared.uow import UnitOfWork


class TasksStore(Protocol):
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
    ) -> list[Task]: ...
    async def get(self, uid: UUID, tid: UUID) -> Task | None: ...
    async def create(self, uid: UUID, title: str) -> UUID: ...
    async def attach(self, tid: UUID, bid: UUID, cid: UUID) -> None: ...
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


class BoardTasks(Action):
    async def execute(self, bid: UUID) -> list[Task]:
        await self.store.board(bid, self.uid)
        return await self.store.read(self.uid, bid)


class GetTask(Action):
    async def execute(self, tid: UUID) -> Task:
        return TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)


class CreateTask(Action):
    async def execute(self, bid: UUID, title: str, cid: UUID) -> UUID:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            tid = await self.store.create(self.uid, title)
            await self.store.attach(tid, bid, cid)
            return tid


class EditTask(Action):
    async def execute(
        self, tid: UUID, title: str, description: str, version: int, properties: str | None
    ) -> None:
        async with self.uow.transaction():
            before = TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.store.edit(tid, title, description, version, properties, self.uid)
            if properties:
                await self.notices.edited(tid, before.assignee, before.due)


class DeleteTask(Action):
    async def execute(self, tid: UUID) -> None:
        async with self.uow.transaction():
            TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid, delete=True)
            await self.store.remove(tid)


class AttachTask(Action):
    async def execute(self, tid: UUID, bid: UUID, cid: UUID) -> None:
        async with self.uow.transaction():
            await self.store.board(bid, self.uid)
            TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.store.attach(tid, bid, cid)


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
                await self.notices.moved(tid, bid, cid)


class SearchTasks(Action):
    async def execute(self, q: str, offset: int, limit: int) -> list[Task]:
        return await self.store.read(self.uid, query=q, offset=offset, limit=limit)


class MyTasks(Action):
    async def execute(
        self,
    ) -> list[Task]:
        return await self.store.read(self.uid, mine=True)
