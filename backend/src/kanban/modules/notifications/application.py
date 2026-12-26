from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from kanban.modules.identity.domain import User
from kanban.modules.notifications.domain import Kind
from kanban.shared.uow import UnitOfWork


@dataclass(frozen=True)
class Notice:
    id: UUID
    kind: Kind
    actor: str
    created: datetime
    seen: bool
    board_id: UUID | None
    task_id: UUID | None
    comment_id: UUID | None
    title: str
    number: int | None
    preview: str | None


@dataclass(frozen=True)
class Feed:
    items: list[Notice]
    unread: int
    more: bool


class Notifications(Protocol):
    async def invited(self, bid: UUID, recipient: UUID) -> None: ...
    async def edited(self, tid: UUID, previous: UUID | None, due: date | None) -> None: ...
    async def moved(self, tid: UUID, bid: UUID, cid: UUID) -> None: ...
    async def commented(self, tid: UUID, comment: UUID, message: str) -> None: ...


class NoticeStore(Protocol):
    async def feed(self, uid: UUID, limit: int) -> Feed: ...
    async def read(self, uid: UUID, nid: UUID | None) -> None: ...


class ListNotifications:
    def __init__(self, store: NoticeStore, user: User):
        self.store = store
        self.uid = user.id

    async def execute(self, limit: int) -> Feed:
        return await self.store.feed(self.uid, limit)


class MarkRead:
    def __init__(self, store: NoticeStore, user: User, uow: UnitOfWork):
        self.store = store
        self.uid = user.id
        self.uow = uow

    async def execute(self, nid: UUID | None = None) -> None:
        async with self.uow.transaction():
            await self.store.read(self.uid, nid)
