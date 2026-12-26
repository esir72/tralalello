from dataclasses import dataclass
from uuid import UUID

from kanban.modules.identity.domain import Forbidden


@dataclass(frozen=True)
class Board:
    id: UUID
    title: str
    color: str
    icon: str
    owner: bool


class BoardAccessPolicy:
    @staticmethod
    def require(role: bool | None, owner: bool = False) -> None:
        if role is None or (owner and not role):
            raise Forbidden
