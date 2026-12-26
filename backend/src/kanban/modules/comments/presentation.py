from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from kanban.modules.comments.application import ReadComments, SendComment
from kanban.modules.comments.domain import Comment


class NewComment(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=4000)


router = APIRouter(prefix="/api/v1", route_class=DishkaRoute, tags=["comments"])


@router.get("/tasks/{tid}/comments")
async def read_comments(action: FromDishka[ReadComments], tid: UUID) -> list[Comment]:
    return await action.execute(tid)


@router.post("/tasks/{tid}/comments")
async def send_comment(action: FromDishka[SendComment], tid: UUID, data: NewComment) -> None:
    await action.execute(tid, data.message)
