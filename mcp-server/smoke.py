import asyncio
import sys
from secrets import token_hex

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


def prepare(base):

    with httpx.Client(base_url=base + "/api/v1/", headers={"X-Kanban": "web"}, timeout=20) as c:
        c.post(
            "auth/register",
            json={
                "email": token_hex(8) + "@example.org",
                "password": token_hex(),
                "name": "MCP",
            },
        ).raise_for_status()
        b = c.post("boards", json={"title": "Test", "icon": "leaf", "color": "#112233"}).json()
        cols = [
            c.put(f"boards/{b}/columns", json={"title": str(i), "color": "#112233"}).json()
            for i in range(2)
        ]
        token = c.post("tokens", json={"name": "sdk"}).raise_for_status().json()
    return b, cols, token


async def run():
    base = sys.argv[1]
    transport = sys.argv[2]
    b, cols, token = await asyncio.to_thread(prepare, base)
    ctx = (
        stdio_client(
            StdioServerParameters(
                command=sys.executable,
                args=["server.py"],
                env={"KANBAN_TOKEN": token, "KANBAN_API": base + "/api/v1"},
            )
        )
        if transport == "stdio"
        else streamablehttp_client(transport, headers={"Authorization": "Bearer " + token})
    )
    async with ctx as streams, ClientSession(*streams[:2]) as session:
        await session.initialize()
        print(len((await session.list_tools()).tools), "tools")

        async def call(name, **kwargs):
            r = await session.call_tool(name, kwargs)
            assert not r.isError, (name, r.content[0].text[:200])
            return r.structuredContent

        await call("list_boards")
        await call("list_columns", board_id=b)
        r = await call("create_task", title="demo", board_id=b, column_id=cols[0])
        if not r:
            raise ValueError("no structured result")
        t = r.get("result", r)
        await call("update_task", task_id=t["id"], title="Edited", version=1)
        await call(
            "move_task",
            task_id=t["id"],
            board_id=b,
            column_id=cols[1],
            placement_version=1,
        )
        assert "Edited" in str(await call("search_tasks", query="Edited"))
        print("workflow OK")


asyncio.run(run())
