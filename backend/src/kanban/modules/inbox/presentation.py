from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from kanban.modules.inbox.application import CaptureTask, ListInbox
from kanban.modules.tasks.domain import Task

router = APIRouter(prefix="/api/v1", route_class=DishkaRoute, tags=["inbox"])


class Capture(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=250)


@router.get("/inbox")
async def inbox(action: FromDishka[ListInbox]) -> list[Task]:
    return await action.execute()


@router.post("/inbox", status_code=201)
async def capture(data: Capture, action: FromDishka[CaptureTask]) -> UUID:
    return await action.execute(data.title)
