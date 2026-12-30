from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from kanban.modules.identity.domain import Forbidden


@dataclass(frozen=True)
class Placement:
    id: UUID
    board_id: UUID
    column_id: UUID
    version: int
    started_at: datetime | None
    finished_at: datetime | None


@dataclass(frozen=True)
class WorkPeriod:
    started: datetime | None = None
    finished: datetime | None = None

    def enter(self, title: str, completed: bool, backlog: bool, now: datetime) -> "WorkPeriod":
        if backlog:
            return WorkPeriod()
        if completed:
            return WorkPeriod(self.started, self.finished or now)
        if title.strip().casefold() in {"в работе", "в процессе", "in progress"}:
            return WorkPeriod(self.started or now)
        return WorkPeriod(self.started)


@dataclass(frozen=True)
class Task:
    id: UUID
    number: int
    creator_id: UUID
    title: str
    description: str
    version: int
    placements: list[Placement]
    priority: str
    due: date | None
    labels: list[str]
    checklist: list[dict[str, str | bool]]
    assignee: UUID | None
    assigned_name: str | None
    attachment_count: int
    label_colors: dict[str, str]
    start_date: date | None


class TaskAccessPolicy:
    @staticmethod
    def require(task: Task | None, uid: UUID, delete: bool = False) -> Task:
        if not task or (delete and task.creator_id != uid):
            raise Forbidden
        return task
