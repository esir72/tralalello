from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from kanban.modules.boards.application import (
    CreateBoard,
    DeleteBoard,
    EditBoard,
    Invite,
    Kick,
    ListBoards,
    Members,
)
from kanban.modules.boards.domain import Board, Member


class BoardData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)
    color: str = Field(pattern="^#[a-fA-F0-9]{6}$")
    icon: str = Field(pattern="^(layers|rocket|leaf|box|star)$")


class InviteData(BaseModel):
    email: EmailStr


router = APIRouter(prefix="/api/v1", route_class=DishkaRoute, tags=["boards"])


@router.get("/boards")
async def list_boards(
    action: FromDishka[ListBoards],
) -> list[Board]:
    return await action.execute()


@router.post("/boards")
async def create_board(action: FromDishka[CreateBoard], data: BoardData) -> UUID:
    return await action.execute(data.title, data.color, data.icon)


@router.put("/boards/{bid}")
async def edit_board(action: FromDishka[EditBoard], bid: UUID, data: BoardData) -> None:
    await action.execute(bid, data.title, data.color, data.icon)


@router.delete("/boards/{bid}")
async def delete_board(action: FromDishka[DeleteBoard], bid: UUID) -> None:
    await action.execute(bid)


@router.get("/boards/{bid}/members")
async def members(action: FromDishka[Members], bid: UUID) -> list[Member]:
    return await action.execute(bid)


@router.post("/boards/{bid}/members")
async def invite(action: FromDishka[Invite], bid: UUID, data: InviteData) -> None:
    await action.execute(bid, data.email)


@router.delete("/boards/{bid}/members/{member}")
async def kick(action: FromDishka[Kick], bid: UUID, member: UUID) -> None:
    await action.execute(bid, member)
