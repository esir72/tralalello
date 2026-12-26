from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class SqlAlchemyUnitOfWork:
    def __init__(self, session: AsyncSession, publish: Callable[[], None] | None = None) -> None:
        self._session = session
        self.publish = publish

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[None]:
        # Include reads that already started a transaction (e.g. authentication).
        try:
            yield
            await self._session.commit()
        except BaseException:
            await self._session.rollback()
            raise
        if self.publish:
            self.publish()
