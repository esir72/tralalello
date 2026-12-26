import asyncio

from dishka import AsyncContainer
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from kanban.modules.identity.infrastructure import digest


class Updates:
    def __init__(self) -> None:
        self.pending = asyncio.Event()

    def publish(self) -> None:
        self.pending.set()
        self.pending = asyncio.Event()


def mount(app: FastAPI, container: AsyncContainer) -> None:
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
                async with container() as scope:
                    session = await scope.get(AsyncSession)
                    current = await session.scalar(
                        text("""SELECT coalesce(version,0) FROM sessions
 LEFT JOIN revisions USING(user_id) WHERE digest=:key AND expires>now()"""),
                        dict(key=key),
                    )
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
