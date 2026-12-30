import asyncio
from io import BytesIO
from typing import BinaryIO
from uuid import UUID

from minio import Minio
from minio.error import MinioException, S3Error
from PIL import Image, ImageOps
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from urllib3 import PoolManager, Timeout
from urllib3.exceptions import HTTPError

from kanban.modules.attachments.application import Attachment, UnsupportedImage
from kanban.modules.identity.domain import Forbidden
from kanban.shared.errors import Unavailable


class SqlFiles:
    def __init__(self, session: AsyncSession):
        self.db = session

    async def list_files(self, tid: UUID) -> list[Attachment]:
        rows = await self.db.execute(
            text("""SELECT id,name,size,uploader FROM attachments
 WHERE task_id=:tid ORDER BY created"""),
            dict(tid=tid),
        )
        return [Attachment(*r) for r in rows]

    async def get(self, tid: UUID, fid: UUID) -> Attachment:
        row = (
            await self.db.execute(
                text("""SELECT id,name,size,uploader FROM attachments
 WHERE task_id=:tid AND id=:fid"""),
                dict(tid=tid, fid=fid),
            )
        ).first()
        if not row:
            raise Forbidden
        return Attachment(*row)

    async def add(self, tid: UUID, item: Attachment) -> None:
        await self.db.execute(
            text("""INSERT INTO attachments(id,task_id,uploader,name,size)
 VALUES(:fid,:tid,:uid,:name,:size)"""),
            dict(fid=item.id, tid=tid, uid=item.uploader, name=item.name, size=item.size),
        )

    async def delete(self, fid: UUID) -> None:
        await self.db.execute(text("DELETE FROM attachments WHERE id=:fid"), dict(fid=fid))

    async def discarded(self) -> list[UUID]:
        return list(await self.db.scalars(text("SELECT id FROM discarded_objects LIMIT 50")))

    async def forget(self, fid: UUID) -> None:
        await self.db.execute(text("DELETE FROM discarded_objects WHERE id=:fid"), dict(fid=fid))


class S3Objects:
    bucket = "task-files"

    def __init__(self, endpoint: str, key: str, secret: str, secure: bool):
        self.client = Minio(
            endpoint,
            key,
            secret,
            secure=secure,
            region="us-east-1",
            http_client=PoolManager(timeout=Timeout(connect=3, read=30), retries=False),
        )

    def _put(self, item: Attachment, stream: BinaryIO) -> None:
        if not self.client.bucket_exists(self.bucket):
            try:
                self.client.make_bucket(self.bucket)
            except S3Error as exc:
                if exc.code != "BucketAlreadyOwnedByYou":
                    raise
        self.client.put_object(self.bucket, item.id.hex, stream, item.size)

    async def put(self, item: Attachment, stream: BinaryIO) -> None:
        try:
            await asyncio.to_thread(self._put, item, stream)
        except (HTTPError, MinioException, OSError) as exc:
            raise Unavailable from exc

    def _read(self, fid: UUID) -> bytes:
        response = self.client.get_object(self.bucket, fid.hex)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    async def read(self, fid: UUID) -> bytes:
        try:
            return await asyncio.to_thread(self._read, fid)
        except (HTTPError, MinioException, OSError) as exc:
            raise Unavailable from exc

    async def remove(self, fid: UUID) -> None:
        try:
            await asyncio.to_thread(self.client.remove_object, self.bucket, fid.hex)
        except (HTTPError, MinioException, OSError) as exc:
            raise Unavailable from exc


class PillowRenderer:
    def __init__(self) -> None:
        self.limit = asyncio.Semaphore(2)

    async def render(self, data: bytes, edge: int) -> bytes:
        async with self.limit:
            return await asyncio.to_thread(self._render, data, edge)

    @staticmethod
    def _render(data: bytes, edge: int) -> bytes:
        try:
            with Image.open(
                BytesIO(data), formats=["JPEG", "PNG", "WEBP", "GIF", "BMP", "AVIF"]
            ) as img:
                if img.width * img.height > 32_000_000:
                    raise UnsupportedImage
                img.thumbnail((edge, edge))
                result = BytesIO()
                ImageOps.exif_transpose(img).convert("RGBA").save(result, "WEBP", quality=88)
                return result.getvalue()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
            raise UnsupportedImage from exc
