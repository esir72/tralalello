from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.modules.tasks.domain import Task, TaskAccessPolicy
from kanban.shared.uow import UnitOfWork


class TasksStore(Protocol):
    async def board(self, bid: UUID, uid: UUID) -> None: ...
    async def read(
        self, uid: UUID, bid: UUID | None = None, tid: UUID | None = None
    ) -> list[Task]: ...
    async def get(self, uid: UUID, tid: UUID) -> Task | None: ...
    async def create(self, uid: UUID, title: str) -> UUID: ...
    async def attach(self, tid: UUID, bid: UUID, cid: UUID) -> None: ...
    async def edit(self, tid: UUID, title: str, description: str, version: int) -> None: ...
    async def remove(self, tid: UUID) -> None: ...


class Action:
    def __init__(self, store: TasksStore, uow: UnitOfWork, user: User):
        self.store = store
        self.uow = uow
        self.uid = user.id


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
    async def execute(self, tid: UUID, title: str, description: str, version: int) -> None:
        async with self.uow.transaction():
            TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid)
            await self.store.edit(tid, title, description, version)


class DeleteTask(Action):
    async def execute(self, tid: UUID) -> None:
        async with self.uow.transaction():
            TaskAccessPolicy.require(await self.store.get(self.uid, tid), self.uid, delete=True)
            await self.store.remove(tid)
