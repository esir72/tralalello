from dataclasses import dataclass
from typing import BinaryIO, Protocol
from uuid import UUID, uuid4

from kanban.modules.identity.domain import Forbidden, User
from kanban.modules.tasks.application import GetTask
from kanban.shared.errors import ApplicationError
from kanban.shared.uow import UnitOfWork


@dataclass(frozen=True)
class Attachment:
    id: UUID
    name: str
    size: int
    uploader: UUID


class InvalidFile(ApplicationError):
    code = "invalid_file"
    message = "Выберите непустой файл до 25 МБ с именем до 240 символов."


class Objects(Protocol):
    async def put(self, item: Attachment, stream: BinaryIO) -> None: ...
    async def read(self, fid: UUID) -> bytes: ...
    async def remove(self, fid: UUID) -> None: ...


class Files(Protocol):
    async def list_files(self, tid: UUID) -> list[Attachment]: ...
    async def get(self, tid: UUID, fid: UUID) -> Attachment: ...
    async def add(self, tid: UUID, item: Attachment) -> None: ...
    async def delete(self, fid: UUID) -> None: ...
    async def discarded(self) -> list[UUID]: ...
    async def forget(self, fid: UUID) -> None: ...


class FileAction:
    def __init__(self, task: GetTask, files: Files, objects: Objects, user: User, uow: UnitOfWork):
        self.task = task
        self.files = files
        self.objects = objects
        self.uid = user.id
        self.uow = uow


class ListFiles(FileAction):
    async def execute(self, tid: UUID) -> list[Attachment]:
        await self.task.execute(tid)
        return await self.files.list_files(tid)


class UploadFile(FileAction):
    async def execute(self, tid: UUID, name: str, size: int, stream: BinaryIO) -> Attachment:
        name = name.replace(chr(92), "/").split("/")[-1].strip()
        if (
            not name.isprintable()
            or name in {"", ".", ".."}
            or len(name) > 240
            or not 0 < size <= 25 * 1024 * 1024
        ):
            raise InvalidFile
        item = Attachment(uuid4(), name, size, self.uid)
        async with self.uow.transaction():
            await self.task.execute(tid)
            await self.files.add(tid, item)
            await self.objects.put(item, stream)
        return item


class DownloadFile(FileAction):
    async def execute(self, tid: UUID, fid: UUID) -> tuple[Attachment, bytes]:
        await self.task.execute(tid)
        item = await self.files.get(tid, fid)
        return item, await self.objects.read(item.id)


class DeleteFile(FileAction):
    async def execute(self, tid: UUID, fid: UUID) -> None:
        async with self.uow.transaction():
            task = await self.task.execute(tid)
            item = await self.files.get(tid, fid)
            if self.uid not in (task.creator_id, item.uploader):
                raise Forbidden
            await self.files.delete(item.id)


class CollectFiles:
    def __init__(self, files: Files, objects: Objects, uow: UnitOfWork):
        self.files = files
        self.objects = objects
        self.uow = uow

    async def execute(self) -> None:
        ids = await self.files.discarded()
        for fid in ids:
            await self.objects.remove(fid)
            async with self.uow.transaction():
                await self.files.forget(fid)


class UnsupportedImage(ApplicationError):
    code = "unsupported_image"
    message = "Предпросмотр недоступен. Скачайте оригинал."


class ImageRenderer(Protocol):
    async def render(self, data: bytes, edge: int) -> bytes: ...


class PreviewImage:
    def __init__(self, download: DownloadFile, renderer: ImageRenderer):
        self.download = download
        self.renderer = renderer

    async def execute(self, tid: UUID, fid: UUID, thumbnail: bool) -> bytes:
        _, data = await self.download.execute(tid, fid)
        return await self.renderer.render(data, 160 if thumbnail else 2560)
