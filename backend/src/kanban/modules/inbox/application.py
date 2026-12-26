from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.modules.tasks.application import TasksStore
from kanban.modules.tasks.domain import Task
from kanban.shared.uow import UnitOfWork


class ListInbox:
    def __init__(self, store: TasksStore, user: User):
        self.store = store
        self.user = user

    async def execute(self) -> list[Task]:
        return await self.store.read(self.user.id, inbox=True)


class CaptureTask:
    def __init__(self, store: TasksStore, user: User, uow: UnitOfWork):
        self.store = store
        self.user = user
        self.uow = uow

    async def execute(self, title: str) -> UUID:
        async with self.uow.transaction():
            return await self.store.create(self.user.id, title)
