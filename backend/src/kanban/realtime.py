import asyncio

from dishka import AsyncContainer
from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.domain import Unauthorized
from kanban.modules.identity.infrastructure import digest


class Updates:
    def __init__(self) -> None:
        self.pending = asyncio.Event()

    def publish(self) -> None:
        self.pending.set()
        self.pending = asyncio.Event()


def mount(app: FastAPI, container: AsyncContainer) -> None:
    async def revision(key: str) -> int | None:
        async with container() as scope:
            session = await scope.get(AsyncSession)
            current = await session.scalar(
                text("""SELECT coalesce(version,0) FROM sessions
 LEFT JOIN revisions USING(user_id) WHERE digest=:key AND expires>now()"""),
                dict(key=key),
            )
        return int(current) if current is not None else None

    @app.get("/api/v1/events/poll", include_in_schema=False)
    async def poll(request: Request, response: Response, after: int | None = None) -> int:
        """Wait for a browser session revision through HTTP-only reverse proxies."""
        response.headers["Cache-Control"] = "private, no-store"
        key = digest(request.cookies.get("session", ""))
        updates = await container.get(Updates)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + 15
        while True:
            signal = updates.pending
            current = await revision(key)
            if current is None:
                raise Unauthorized
            if current != after or loop.time() >= deadline:
                return current
            try:
                await asyncio.wait_for(signal.wait(), min(2, deadline - loop.time()))
            except TimeoutError:
                continue

    @app.websocket("/api/v1/events")
    async def events(socket: WebSocket) -> None:
        origin = socket.headers.get("origin", "")
        host = socket.headers.get("host")
        if origin not in {f"https://{host}", f"http://{host}"} or not socket.cookies.get("session"):
            await socket.close()
            return
        key = digest(socket.cookies["session"])
        updates = await container.get(Updates)
        version = None
        try:
            while True:
                signal = updates.pending
                current = await revision(key)
                if current is None:
                    await socket.close(code=4401)
                    return
                if version is None:
                    await socket.accept()
                if current != version:
                    version = current
                    await socket.send_json({"version": current})
                try:
                    await asyncio.wait_for(signal.wait(), 10)
                except TimeoutError:
                    await socket.send_json({"ping": True})
        except (WebSocketDisconnect, OSError):
            return
