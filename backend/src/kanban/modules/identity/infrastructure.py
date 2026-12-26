import asyncio
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.domain import DuplicateEmail, Unauthorized, User


def digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


class SqlIdentityStore:
    def __init__(self, session: AsyncSession, hasher: PasswordHasher):
        self.db = session
        self.hasher = hasher

    async def create(self, name: str, email: str, password: str) -> UUID:
        hashed = await asyncio.to_thread(self.hasher.hash, password)
        result: UUID | None = await self.db.scalar(
            text("""INSERT INTO users(name,email,password_hash) VALUES(:name,:email,:hashed)
 ON CONFLICT(email) DO NOTHING RETURNING id"""),
            dict(name=name, email=email, hashed=hashed),
        )
        if not result:
            raise DuplicateEmail
        return result

    async def verify(self, email: str, password: str) -> UUID:
        row = (
            await self.db.execute(
                text("SELECT id,password_hash FROM users WHERE email=:email"), dict(email=email)
            )
        ).one_or_none()
        if not row:
            raise Unauthorized
        try:
            await asyncio.to_thread(self.hasher.verify, row.password_hash, password)
        except VerifyMismatchError as exc:
            raise Unauthorized from exc
        uid: UUID = row.id
        return uid

    async def issue(self, user: UUID) -> str:
        token = token_urlsafe(32)
        await self.db.execute(
            text("INSERT INTO sessions(user_id,digest) VALUES(:uid,:key)"),
            dict(uid=user, key=digest(token)),
        )
        return token

    async def resolve(self, token: str) -> User | None:
        row = (
            await self.db.execute(
                text("""SELECT id,name,email FROM users JOIN sessions ON user_id=id
 WHERE digest=:key AND expires>now()"""),
                dict(key=digest(token)),
            )
        ).one_or_none()
        return User(*row) if row else None

    async def revoke(self, token: str) -> None:
        await self.db.execute(
            text("DELETE FROM sessions WHERE digest=:key"), dict(key=digest(token))
        )

    async def rename(self, user: UUID, name: str) -> None:
        await self.db.execute(
            text("UPDATE users SET name=:name WHERE id=:uid"), dict(name=name, uid=user)
        )
