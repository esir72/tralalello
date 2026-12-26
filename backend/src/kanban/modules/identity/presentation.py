from typing import Annotated

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, EmailStr, Field, StringConstraints

from kanban.bootstrap.config import Settings
from kanban.modules.identity.application import Login, Logout, Register, Rename
from kanban.modules.identity.domain import User

router = APIRouter(prefix="/api/v1/auth", route_class=DishkaRoute, tags=["identity"])


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class Profile(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]


class Registration(Credentials, Profile):
    pass


def cookie(response: Response, token: str, settings: Settings) -> None:
    response.set_cookie(
        "session",
        token,
        max_age=2592000,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookie,
    )


@router.post("/register", status_code=201)
async def register(
    data: Registration,
    response: Response,
    action: FromDishka[Register],
    settings: FromDishka[Settings],
) -> None:
    cookie(response, await action.execute(data.name, data.email, data.password), settings)


@router.post("/login")
async def login(
    data: Credentials, response: Response, action: FromDishka[Login], settings: FromDishka[Settings]
) -> None:
    cookie(response, await action.execute(data.email, data.password), settings)


@router.post("/logout")
async def logout(request: Request, response: Response, action: FromDishka[Logout]) -> None:
    await action.execute(request.cookies.get("session", ""))
    response.delete_cookie("session")


@router.get("/me")
async def me(user: FromDishka[User]) -> User:
    return user


@router.patch("/me")
async def rename(data: Profile, user: FromDishka[User], action: FromDishka[Rename]) -> None:
    await action.execute(user, data.name)
