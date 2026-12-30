from typing import Protocol
from uuid import UUID

from kanban.modules.comments.domain import Comment
from kanban.modules.identity.domain import User
from kanban.modules.notifications.application import Notifications
from kanban.modules.tasks.application import TasksStore
from kanban.modules.tasks.domain import TaskAccessPolicy
from kanban.shared.uow import UnitOfWork


class CommentsStore(Protocol):
    async def list_for(self, tid: UUID) -> list[Comment]: ...
    async def add(self, tid: UUID, uid: UUID, message: str) -> UUID: ...


class Action:
    def __init__(
        self,
        notices: Notifications,
        store: CommentsStore,
        uow: UnitOfWork,
        user: User,
        tasks: TasksStore,
    ):
        self.tasks = tasks
        self.store = store
        self.uow = uow
        self.uid = user.id
        self.notices = notices


class ReadComments(Action):
    async def execute(self, tid: UUID) -> list[Comment]:
        TaskAccessPolicy.require(await self.tasks.get(self.uid, tid), self.uid)
        return await self.store.list_for(tid)


class SendComment(Action):
    async def execute(self, tid: UUID, message: str) -> None:
        async with self.uow.transaction():
            TaskAccessPolicy.require(await self.tasks.get(self.uid, tid), self.uid)
            cid = await self.store.add(tid, self.uid, message)
            await self.notices.commented(tid, cid, message)
