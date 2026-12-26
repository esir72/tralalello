from typing import Protocol
from uuid import UUID

from kanban.modules.boards.domain import Board, BoardAccessPolicy, Member
from kanban.modules.identity.domain import Forbidden, User
from kanban.shared.uow import UnitOfWork


class BoardsStore(Protocol):
    async def access(self, bid: UUID, uid: UUID) -> bool | None: ...
    async def boards(self, uid: UUID) -> list[Board]: ...
    async def create(self, uid: UUID, title: str, color: str, icon: str) -> UUID: ...
    async def edit(self, bid: UUID, title: str, color: str, icon: str) -> None: ...
    async def remove(self, bid: UUID) -> None: ...
    async def members(self, bid: UUID) -> list[Member]: ...
    async def invite(self, bid: UUID, email: str) -> None: ...
    async def kick(self, bid: UUID, member: UUID) -> None: ...


class Action:
    def __init__(self, store: BoardsStore, uow: UnitOfWork, user: User):
        self.store = store
        self.uow = uow
        self.uid = user.id


class ListBoards(Action):
    async def execute(
        self,
    ) -> list[Board]:
        return await self.store.boards(self.uid)


class CreateBoard(Action):
    async def execute(self, title: str, color: str, icon: str) -> UUID:
        async with self.uow.transaction():
            return await self.store.create(self.uid, title, color, icon)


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
            await self.store.invite(bid, email.lower())


class Kick(Action):
    async def execute(self, bid: UUID, member: UUID) -> None:
        async with self.uow.transaction():
            role = await self.store.access(bid, self.uid)
            BoardAccessPolicy.require(role, owner=self.uid != member)
            if role and self.uid == member:
                raise Forbidden
            await self.store.kick(bid, member)
