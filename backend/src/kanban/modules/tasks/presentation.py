from datetime import date
from typing import Annotated, Literal, Self
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from kanban.modules.tasks.application import (
    AttachTask,
    BoardTasks,
    CreateLabel,
    CreateTask,
    DeleteTask,
    DetachTask,
    EditTask,
    GetTask,
    ListLabels,
    MoveTask,
    MyTasks,
    PlanTask,
    SearchTasks,
)
from kanban.modules.tasks.domain import Task


class Title(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=250)


class CheckItem(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    done: bool


class Properties(BaseModel):
    priority: Literal["normal", "high", "low"]
    due: date | None
    start_date: date | None = None
    labels: list[Annotated[str, Field(min_length=1, max_length=40)]] = Field(max_length=8)
    label_colors: dict[
        Annotated[str, Field(min_length=1, max_length=40)],
        Annotated[str, Field(pattern="^#[0-9a-fA-F]{6}$")],
    ] = Field(default_factory=dict, max_length=8)
    checklist: list[CheckItem] = Field(max_length=60)
    assignee: UUID | Literal["keep", ""]

    @model_validator(mode="after")
    def check_interval(self) -> Self:
        if self.start_date and (not self.due or self.start_date > self.due):
            raise ValueError("Укажите срок не раньше даты начала.")
        return self


class NewTask(Title):
    cid: UUID
    description: str = Field(default="", max_length=10000)
    fields: Properties | None = None


class EditData(Title):
    fields: Properties | None = None

    @property
    def properties(self) -> str | None:
        return self.fields.model_dump_json(exclude_unset=True) if self.fields else None

    description: str = Field(max_length=10000)
    version: int


class PlanData(Title):
    description: str = Field(max_length=10000)
    fields: Properties
    version: int
    placement_version: int
    cid: UUID


class Target(BaseModel):
    cid: UUID


class MoveData(Target):
    version: int
    before: UUID | None = None


router = APIRouter(prefix="/api/v1", route_class=DishkaRoute, tags=["tasks"])


@router.get("/boards/{bid}/tasks")
async def board_tasks(action: FromDishka[BoardTasks], bid: UUID) -> list[Task]:
    return await action.execute(bid)


@router.get("/tasks/{tid}")
async def get_task(action: FromDishka[GetTask], tid: UUID) -> Task:
    return await action.execute(tid)


@router.post("/boards/{bid}/tasks")
async def create_task(action: FromDishka[CreateTask], bid: UUID, data: NewTask) -> UUID:
    return await action.execute(
        bid,
        data.title,
        data.cid,
        data.description,
        data.fields.model_dump_json(exclude_unset=True) if data.fields else None,
    )


@router.patch("/tasks/{tid}")
async def edit_task(action: FromDishka[EditTask], tid: UUID, data: EditData) -> None:
    await action.execute(tid, data.title, data.description, data.version, data.properties)


@router.delete("/tasks/{tid}")
async def delete_task(action: FromDishka[DeleteTask], tid: UUID) -> None:
    await action.execute(tid)


@router.post("/tasks/{tid}/placements/{bid}")
async def attach_task(action: FromDishka[AttachTask], tid: UUID, bid: UUID, data: Target) -> None:
    await action.execute(tid, bid, data.cid)


@router.delete("/tasks/{tid}/placements/{bid}")
async def detach_task(action: FromDishka[DetachTask], tid: UUID, bid: UUID) -> None:
    await action.execute(tid, bid)


@router.patch("/tasks/{tid}/placements/{bid}")
async def move_task(action: FromDishka[MoveTask], tid: UUID, bid: UUID, data: MoveData) -> None:
    await action.execute(tid, bid, data.cid, data.version, data.before)


@router.post("/tasks/{tid}/placements/{bid}/plan")
async def plan_task(action: FromDishka[PlanTask], tid: UUID, bid: UUID, data: PlanData) -> None:
    """Move from backlog and save shared task fields atomically."""
    await action.execute(
        tid,
        bid,
        data.cid,
        data.placement_version,
        data.title,
        data.description,
        data.version,
        data.fields.model_dump_json(exclude_unset=True),
    )


@router.get("/tasks")
async def search_tasks(
    action: FromDishka[SearchTasks],
    q: Annotated[str, Query(max_length=250)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[Task]:
    """Search visible tasks by text or exact task number (123, #123 or №123)."""
    return await action.execute(q, offset, limit)


@router.get("/my-tasks")
async def my_tasks(
    action: FromDishka[MyTasks],
) -> list[Task]:
    return await action.execute()


class NewLabel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=40)
    color: str = Field(pattern="^#[0-9a-fA-F]{6}$")


@router.post("/labels")
async def create_label(
    action: FromDishka[CreateLabel], data: NewLabel, bid: UUID | None = None
) -> dict[str, str | None]:
    """Add a board or personal label. Existing names retain their original color."""
    return await action.execute(bid, data.name, data.color)


@router.get("/labels")
async def labels(action: FromDishka[ListLabels], bid: UUID | None = None) -> dict[str, str | None]:
    """Labels for a shared board, or the user's personal labels when bid is omitted."""
    return await action.execute(bid)
