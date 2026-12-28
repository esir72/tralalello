from typing import BinaryIO
from uuid import UUID

from vercel.blob import BlobError, delete_blob, get_blob, put_blob

from kanban.modules.attachments.application import Attachment, InvalidFile
from kanban.shared.errors import Unavailable


class BlobObjects:
    async def put(self, item: Attachment, stream: BinaryIO) -> None:
        if item.size > 4 * 1024 * 1024:
            raise InvalidFile
        try:
            await put_blob(item.id.hex, stream.read(), access="private")
        except BlobError as exc:
            raise Unavailable from exc

    async def read(self, fid: UUID) -> bytes:
        try:
            return (await get_blob(fid.hex, access="private")).body
        except BlobError as exc:
            raise Unavailable from exc

    async def remove(self, fid: UUID) -> None:
        try:
            await delete_blob(fid.hex)
        except BlobError as exc:
            raise Unavailable from exc
