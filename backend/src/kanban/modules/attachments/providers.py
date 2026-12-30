import asyncio

import structlog
from dishka import AsyncContainer, Provider, Scope

from kanban.bootstrap.config import Settings
from kanban.modules.attachments import application as a
from kanban.modules.attachments.infrastructure import PillowRenderer, S3Objects, SqlFiles


def storage(settings: Settings) -> a.Objects:
    if settings.use_blob:
        from kanban.modules.attachments.blob import BlobObjects

        return BlobObjects()
    return S3Objects(
        settings.s3_endpoint,
        settings.s3_access.get_secret_value(),
        settings.s3_secret.get_secret_value(),
        settings.s3_secure,
    )


def provider() -> Provider:
    p = Provider(scope=Scope.REQUEST)
    p.provide(storage, scope=Scope.APP)
    p.provide(PillowRenderer, provides=a.ImageRenderer, scope=Scope.APP)
    p.provide(a.PreviewImage)
    p.provide(SqlFiles, provides=a.Files)
    for cls in (a.ListFiles, a.UploadFile, a.DownloadFile, a.DeleteFile, a.CollectFiles):
        p.provide(cls)
    return p


async def collect(container: AsyncContainer) -> None:
    while True:
        await asyncio.sleep(30)
        try:
            async with container() as scope:
                await (await scope.get(a.CollectFiles)).execute()
        except Exception as exc:
            structlog.get_logger().warning("file_cleanup_failed", error_type=type(exc).__name__)
