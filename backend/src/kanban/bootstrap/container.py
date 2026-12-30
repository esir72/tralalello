import ssl
from collections.abc import AsyncIterator

from dishka import AsyncContainer, Provider, Scope, from_context, make_async_container, provide
from dishka.integrations.fastapi import FastapiProvider
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from kanban.bootstrap.config import Settings
from kanban.bootstrap.features import features
from kanban.modules.attachments.providers import provider as attachment_provider
from kanban.modules.boards.providers import provider as boards_provider
from kanban.modules.comments.providers import provider as comments_provider
from kanban.modules.inbox.providers import provider as inbox_provider
from kanban.modules.integrations.providers import provider as integrations_provider
from kanban.modules.notifications.providers import provider as notifications_provider
from kanban.modules.tasks.providers import provider as tasks_provider
from kanban.realtime import Updates
from kanban.shared.database import SqlAlchemyUnitOfWork
from kanban.shared.uow import UnitOfWork


class DatabaseProvider(Provider):
    updates = provide(Updates, scope=Scope.APP)
    settings = from_context(Settings, scope=Scope.APP)

    @provide(scope=Scope.APP)
    async def engine(self, settings: Settings) -> AsyncIterator[AsyncEngine]:
        engine = create_async_engine(
            settings.database_url,
            pool_pre_ping=True,
            hide_parameters=True,
            connect_args={
                "timeout": 12 if settings.db_tls else 3,
                "command_timeout": 5,
                **({"ssl": ssl.create_default_context()} if settings.db_tls else {}),
            },
        )
        try:
            yield engine
        finally:
            await engine.dispose()

    @provide(scope=Scope.APP)
    def factory(self, engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
        return async_sessionmaker(engine, expire_on_commit=False)

    @provide(scope=Scope.REQUEST)
    async def session(
        self, factory: async_sessionmaker[AsyncSession]
    ) -> AsyncIterator[AsyncSession]:
        async with factory() as session:
            yield session

    @provide(scope=Scope.REQUEST)
    def uow(self, session: AsyncSession, updates: Updates) -> UnitOfWork:
        return SqlAlchemyUnitOfWork(session, updates.publish)


def build_container(settings: Settings) -> AsyncContainer:
    return make_async_container(
        DatabaseProvider(),
        comments_provider(),
        notifications_provider(),
        integrations_provider(),
        inbox_provider(),
        tasks_provider(),
        attachment_provider(),
        boards_provider(),
        features(),
        FastapiProvider(),
        context={Settings: settings},
    )
