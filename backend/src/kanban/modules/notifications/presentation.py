from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Query

from kanban.modules.notifications.application import Feed, ListNotifications, MarkRead

router = APIRouter(prefix="/api/v1/notifications", route_class=DishkaRoute, tags=["notifications"])


@router.get("")
async def notifications(
    action: FromDishka[ListNotifications], limit: int = Query(30, ge=1)
) -> Feed:
    return await action.execute(limit)


@router.post("/read")
async def read_all(action: FromDishka[MarkRead]) -> None:
    await action.execute()


@router.post("/{nid}/read")
async def read_one(nid: UUID, action: FromDishka[MarkRead]) -> None:
    await action.execute(nid)
