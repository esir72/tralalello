from typing import Annotated
from urllib.parse import quote
from uuid import UUID

from dishka.integrations.fastapi import DishkaRoute, FromDishka
from fastapi import APIRouter, File, Response, UploadFile

from kanban.modules.attachments import application as a

router = APIRouter(
    prefix="/api/v1/tasks/{tid}/attachments", route_class=DishkaRoute, tags=["attachments"]
)


@router.get("")
async def attachments(tid: UUID, action: FromDishka[a.ListFiles]) -> list[a.Attachment]:
    return await action.execute(tid)


@router.post("", status_code=201)
async def upload(
    tid: UUID, file: Annotated[UploadFile, File()], action: FromDishka[a.UploadFile]
) -> a.Attachment:
    """Upload one nonempty file (up to 25 MiB)."""
    return await action.execute(tid, file.filename or "", file.size or 0, file.file)


@router.get(
    "/{fid}",
    response_class=Response,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
async def download(tid: UUID, fid: UUID, action: FromDishka[a.DownloadFile]) -> Response:
    item, data = await action.execute(tid, fid)
    return Response(
        data,
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": "attachment; filename*=UTF-8''" + quote(item.name, safe=""),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
            "Content-Security-Policy": "sandbox",
        },
    )


@router.delete("/{fid}", status_code=204)
async def delete_attachment(tid: UUID, fid: UUID, action: FromDishka[a.DeleteFile]) -> None:
    """Only the uploader or task creator can delete an attachment."""
    await action.execute(tid, fid)


@router.get(
    "/{fid}/preview", response_class=Response, responses={200: {"content": {"image/webp": {}}}}
)
async def preview(
    tid: UUID, fid: UUID, action: FromDishka[a.PreviewImage], thumbnail: bool = False
) -> Response:
    """Return a static WebP preview at up to 2560 px or a 160 px thumbnail."""
    data = await action.execute(tid, fid, thumbnail)
    return Response(
        data,
        media_type="image/webp",
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )
