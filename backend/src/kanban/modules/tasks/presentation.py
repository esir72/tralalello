from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from kanban.modules.tasks.application import BoardTasks, CreateTask, DeleteTask, EditTask, GetTask
from kanban.modules.tasks.domain import Task


class Title(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=250)


class NewTask(Title):
    cid: UUID


class EditData(Title):
    description: str = Field(max_length=10000)
    version: int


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
