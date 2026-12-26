from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from kanban.modules.integrations.application import GetTokens, IssueToken, RevokeToken
from kanban.modules.integrations.domain import TokenInfo


class TokenName(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=64)


router = APIRouter(prefix="/api/v1", route_class=DishkaRoute, tags=["integrations"])


@router.post("/tokens")
async def issue_token(action: FromDishka[IssueToken], data: TokenName) -> str:
    return await action.execute(data.name)


@router.get("/tokens")
async def get_tokens(
    action: FromDishka[GetTokens],
) -> list[TokenInfo]:
    return await action.execute()


@router.delete("/tokens/{key}")
async def revoke_token(action: FromDishka[RevokeToken], key: UUID) -> None:
    await action.execute(key)
