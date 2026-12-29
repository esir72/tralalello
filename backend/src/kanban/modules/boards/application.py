from datetime import datetime
from typing import Protocol
from uuid import UUID

from kanban.modules.boards.domain import (
    Board,
    BoardAccessPolicy,
    CardActivity,
    Column,
    CreatedLink,
    Invitation,
    InviteLink,
    Member,
)
from kanban.modules.identity.domain import Conflict, Forbidden, User
from kanban.modules.notifications.application import Notifications
from kanban.shared.uow import UnitOfWork


class BoardsStore(Protocol):
    async def create_link(self, bid: UUID) -> CreatedLink: ...
    async def links(self, bid: UUID) -> list[InviteLink]: ...
    async def revoke_link(self, bid: UUID, lid: UUID) -> None: ...
    async def preview_link(self, code: str, uid: UUID) -> Invitation: ...
    async def accept_link(self, code: str, uid: UUID) -> UUID: ...
    async def access(self, bid: UUID, uid: UUID) -> bool | None: ...
    async def activity(self, bid: UUID, uid: UUID) -> list[CardActivity]: ...
    async def mark_seen(
        self, bid: UUID, uid: UUID, through: datetime, tid: UUID | None
    ) -> None: ...
    async def boards(self, uid: UUID) -> list[Board]: ...
    async def create(self, uid: UUID, title: str, color: str, icon: str) -> UUID: ...
    async def edit(self, bid: UUID, title: str, color: str, icon: str) -> None: ...
    async def remove(self, bid: UUID) -> None: ...
    async def members(self, bid: UUID) -> list[Member]: ...
    async def invite(self, bid: UUID, email: str) -> UUID: ...
    async def kick(self, bid: UUID, member: UUID) -> None: ...
    async def lock_board(self, bid: UUID) -> None: ...
    async def columns(self, bid: UUID) -> list[Column]: ...
    async def ensure_backlog(self, bid: UUID) -> UUID: ...
    async def column(
        self, bid: UUID, cid: UUID | None, title: str, color: str, completed: bool
    ) -> UUID: ...
    async def discard(self, bid: UUID, cid: UUID) -> None: ...
    async def reorder(self, bid: UUID, ids: list[UUID]) -> None: ...


class Action:
    def __init__(self, notices: Notifications, store: BoardsStore, uow: UnitOfWork, user: User):
        self.store = store
        self.uow = uow
        self.uid = user.id
        self.notices = notices


class ListBoards(Action):
    async def execute(
        self,
    ) -> list[Board]:
        return await self.store.boards(self.uid)


DEFAULT_COLUMNS = (
    ("К выполнению", "#5883a5", False),
    ("В работе", "#3677c1", False),
    ("Проверка", "#935ec0", False),
    ("Готово", "#298365", True),
)


class ListActivity(Action):
    async def execute(self, bid: UUID) -> list[CardActivity]:
        BoardAccessPolicy.require(await self.store.access(bid, self.uid))
        return await self.store.activity(bid, self.uid)


class MarkBoardSeen(Action):
    async def execute(self, bid: UUID, through: datetime, tid: UUID | None) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid))
            await self.store.mark_seen(bid, self.uid, through, tid)


class CreateBoard(Action):
    async def execute(self, title: str, color: str, icon: str) -> UUID:
        async with self.uow.transaction():
            bid = await self.store.create(self.uid, title, color, icon)
            for name, shade, completed in DEFAULT_COLUMNS:
                await self.store.column(bid, None, name, shade, completed)
            return bid


class EditBoard(Action):
    async def execute(self, bid: UUID, title: str, color: str, icon: str) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid), owner=True)
            await self.store.edit(bid, title, color, icon)


class DeleteBoard(Action):
    async def execute(self, bid: UUID) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid), owner=True)
            await self.store.remove(bid)


class Members(Action):
    async def execute(self, bid: UUID) -> list[Member]:
        BoardAccessPolicy.require(await self.store.access(bid, self.uid))
        return await self.store.members(bid)


class Invite(Action):
    async def execute(self, bid: UUID, email: str) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid), owner=True)
            recipient = await self.store.invite(bid, email.lower())
            await self.notices.invited(bid, recipient)


class Kick(Action):
    async def execute(self, bid: UUID, member: UUID) -> None:
        async with self.uow.transaction():
            role = await self.store.access(bid, self.uid)
            BoardAccessPolicy.require(role, owner=self.uid != member)
            if role and self.uid == member:
                raise Forbidden
            await self.store.kick(bid, member)


class ListColumns(Action):
    async def execute(self, bid: UUID) -> list[Column]:
        BoardAccessPolicy.require(await self.store.access(bid, self.uid))
        return await self.store.columns(bid)


class EnsureBacklog(Action):
    async def execute(self, bid: UUID) -> UUID:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid))
            await self.store.lock_board(bid)
            return await self.store.ensure_backlog(bid)


class SaveColumn(Action):
    async def execute(
        self, bid: UUID, cid: UUID | None, title: str, color: str, completed: bool
    ) -> UUID:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid))
            await self.store.lock_board(bid)
            return await self.store.column(bid, cid, title, color, completed)


class DeleteColumn(Action):
    async def execute(self, bid: UUID, cid: UUID) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid))
            await self.store.lock_board(bid)
            await self.store.discard(bid, cid)


class ReorderColumns(Action):
    async def execute(self, bid: UUID, ids: list[UUID]) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid))
            await self.store.lock_board(bid)
            cols = [c for c in await self.store.columns(bid) if not c.backlog]
            if not cols or len(ids) != len(cols) or set(ids) != {c.id for c in cols}:
                raise Conflict
            await self.store.reorder(bid, ids)


class CreateLink(Action):
    async def execute(self, bid: UUID) -> CreatedLink:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid), owner=True)
            return await self.store.create_link(bid)


class ListLinks(Action):
    async def execute(self, bid: UUID) -> list[InviteLink]:
        BoardAccessPolicy.require(await self.store.access(bid, self.uid), owner=True)
        return await self.store.links(bid)


class RevokeLink(Action):
    async def execute(self, bid: UUID, lid: UUID) -> None:
        async with self.uow.transaction():
            BoardAccessPolicy.require(await self.store.access(bid, self.uid), owner=True)
            await self.store.revoke_link(bid, lid)


class PreviewLink(Action):
    async def execute(self, code: str) -> Invitation:
        return await self.store.preview_link(code, self.uid)


class AcceptLink(Action):
    async def execute(self, code: str) -> UUID:
        async with self.uow.transaction():
            return await self.store.accept_link(code, self.uid)
