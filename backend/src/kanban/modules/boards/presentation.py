from typing import Literal
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, EmailStr, Field

from kanban.modules.boards.application import (
    AcceptLink,
    CreateBoard,
    CreateLink,
    DeleteBoard,
    DeleteColumn,
    EditBoard,
    EnsureBacklog,
    Invite,
    Kick,
    ListActivity,
    ListBoards,
    ListColumns,
    ListLinks,
    MarkBoardSeen,
    Members,
    PreviewLink,
    ReorderColumns,
    RevokeLink,
    SaveColumn,
)
from kanban.modules.boards.domain import (
    Board,
    CardActivity,
    Column,
    CreatedLink,
    Invitation,
    InviteLink,
    Member,
)


class BoardData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)
    color: str = Field(pattern="^#[a-fA-F0-9]{6}$")
    icon: Literal[
        "layers",
        "rocket",
        "box",
        "briefcase",
        "clipboardlist",
        "users",
        "target",
        "calendar",
        "chartpie",
        "folderkanban",
        "presentation",
        "handshake",
        "codexml",
        "laptop",
        "smartphone",
        "database",
        "server",
        "cloud",
        "bot",
        "bug",
        "terminal",
        "cpu",
        "globe",
        "wrench",
        "leaf",
        "house",
        "plane",
        "bike",
        "music",
        "bookopen",
        "camera",
        "palette",
        "coffee",
        "graduationcap",
        "gamepad2",
        "shoppingbag",
        "star",
        "heart",
        "flame",
        "zap",
        "lightbulb",
        "flag",
        "trophy",
        "gem",
        "sparkles",
        "compass",
        "sun",
        "moon",
    ]


class InviteData(BaseModel):
    email: EmailStr


class ColumnData(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=80)
    color: str = Field(pattern="^#[a-fA-F0-9]{6}$")
    completed: bool = False
    cid: UUID | None = None


router = APIRouter(prefix="/api/v1", route_class=DishkaRoute, tags=["boards"])


@router.get("/boards")
async def list_boards(
    action: FromDishka[ListBoards],
) -> list[Board]:
    return await action.execute()


@router.get("/boards/{bid}/activity")
async def list_activity(action: FromDishka[ListActivity], bid: UUID) -> list[CardActivity]:
    """Unread changes on this board, grouped by task, newest first."""
    return await action.execute(bid)


class SeenData(BaseModel):
    task_id: UUID | None = None
    through: AwareDatetime


@router.post("/boards/{bid}/seen")
async def mark_seen(action: FromDishka[MarkBoardSeen], bid: UUID, data: SeenData) -> None:
    """Acknowledge one task (task_id) or the board up to latest_activity."""
    await action.execute(bid, data.through, data.task_id)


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


@router.put("/boards/{bid}/backlog")
async def ensure_backlog(action: FromDishka[EnsureBacklog], bid: UUID) -> UUID:
    """Enable the board backlog or return its existing column ID."""
    return await action.execute(bid)


@router.get("/boards/{bid}/columns")
async def list_columns(action: FromDishka[ListColumns], bid: UUID) -> list[Column]:
    return await action.execute(bid)


@router.put("/boards/{bid}/columns")
async def save_column(action: FromDishka[SaveColumn], bid: UUID, data: ColumnData) -> UUID:
    return await action.execute(bid, data.cid, data.title, data.color, data.completed)


@router.delete("/boards/{bid}/columns/{cid}")
async def delete_column(action: FromDishka[DeleteColumn], bid: UUID, cid: UUID) -> None:
    await action.execute(bid, cid)


@router.put("/boards/{bid}/order")
async def reorder_columns(action: FromDishka[ReorderColumns], bid: UUID, ids: list[UUID]) -> None:
    await action.execute(bid, ids)


class InviteCode(BaseModel):
    code: str = Field(min_length=1, max_length=128)


@router.post("/boards/{bid}/invite-links", status_code=201)
async def create_link(action: FromDishka[CreateLink], bid: UUID, response: Response) -> CreatedLink:
    """Issue a one-use invitation valid for seven days. The code is shown only once."""
    response.headers["Cache-Control"] = "no-store"
    return await action.execute(bid)


@router.get("/boards/{bid}/invite-links")
async def list_links(action: FromDishka[ListLinks], bid: UUID) -> list[InviteLink]:
    return await action.execute(bid)


@router.delete("/boards/{bid}/invite-links/{lid}", status_code=204)
async def revoke_link(action: FromDishka[RevokeLink], bid: UUID, lid: UUID) -> None:
    await action.execute(bid, lid)


@router.post("/invites/preview")
async def preview_link(action: FromDishka[PreviewLink], data: InviteCode) -> Invitation:
    return await action.execute(data.code)


@router.post("/invites/accept")
async def accept_link(action: FromDishka[AcceptLink], data: InviteCode) -> UUID:
    """Join as a member. Opening as an existing member preserves the invitation."""
    return await action.execute(data.code)
