from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from kanban.modules.identity.domain import Conflict, Forbidden


@dataclass(frozen=True)
class Board:
    id: UUID
    title: str
    color: str
    icon: str
    owner: bool
    new_tasks: int
    new_comments: int
    new_files: int
    latest_activity: datetime | None


@dataclass(frozen=True)
class CardActivity:
    task_id: UUID
    new_tasks: int
    new_comments: int
    new_files: int
    latest_activity: datetime


class BoardAccessPolicy:
    @staticmethod
    def require(role: bool | None, owner: bool = False) -> None:
        if role is None or (owner and not role):
            raise Forbidden


@dataclass(frozen=True)
class Member:
    id: UUID
    name: str
    owner: bool


class InvitationError(Conflict):
    message = "Пользователь не зарегистрирован или уже участвует в доске."


@dataclass(frozen=True)
class Column:
    id: UUID
    title: str
    color: str
    completed: bool
    position: int
    backlog: bool


class ColumnOccupied(Conflict):
    message = "Сначала перенесите задачи в другую колонку."


@dataclass(frozen=True)
class InviteLink:
    id: UUID
    expires: datetime


@dataclass(frozen=True)
class CreatedLink:
    link: InviteLink
    code: str


@dataclass(frozen=True)
class Invitation:
    title: str
    member: bool


class InvalidInvite(Conflict):
    message = "Ссылка уже использована, отозвана или истёк срок её действия. Попросите новую."
