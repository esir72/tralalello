from typing import Annotated
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict, Field

from kanban.modules.tasks.application import (
    AttachTask,
    BoardTasks,
    CreateTask,
    DeleteTask,
    DetachTask,
    EditTask,
    GetTask,
    MoveTask,
    SearchTasks,
)
from kanban.modules.tasks.domain import Task


class Title(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=250)


class NewTask(Title):
    cid: UUID


class EditData(Title):
    description: str = Field(max_length=10000)
    version: int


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
    return await action.execute(bid, data.title, data.cid)


@router.patch("/tasks/{tid}")
async def edit_task(action: FromDishka[EditTask], tid: UUID, data: EditData) -> None:
    await action.execute(tid, data.title, data.description, data.version)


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


@router.get("/tasks")
async def search_tasks(
    action: FromDishka[SearchTasks],
    q: Annotated[str, Query(max_length=250)] = "",
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> list[Task]:
    return await action.execute(q, offset, limit)
