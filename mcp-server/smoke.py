import asyncio
import sys
from base64 import urlsafe_b64encode
from hashlib import sha256
from secrets import token_hex, token_urlsafe
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


def oauth_token(c, base):
    resource = base + "/mcp"
    challenge = c.post(resource)
    discovery = base + "/.well-known/oauth-protected-resource/mcp"
    assert challenge.status_code == 401 and discovery in challenge.headers["www-authenticate"]
    assert c.get(discovery).raise_for_status().json()["resource"] == resource
    meta = c.get(base + "/.well-known/oauth-authorization-server").raise_for_status().json()
    assert meta["issuer"] == base and meta["token_endpoint"] == base + "/api/v1/oauth/token"
    verifier = token_urlsafe(48)
    state = token_hex()
    fields = {
        "client_id": "https://chatgpt.com/oauth/client.json",
        "redirect_uri": "https://chatgpt.com/connector_platform_oauth_redirect",
        "resource": resource,
    }
    query = urlencode(dict(
        fields, response_type="code", scope="mcp", state=state, code_challenge_method="S256",
        code_challenge=urlsafe_b64encode(sha256(verifier.encode()).digest()).decode().rstrip("="),
    ))
    uid = c.get("auth/me").raise_for_status().json()["id"]
    decision = c.post("oauth/consent", json=dict(allow=True, user_id=uid, query=query))
    callback = decision.raise_for_status().json()["redirect"]
    assert callback.startswith(fields["redirect_uri"] + "?")
    response = parse_qs(urlsplit(callback).query)
    assert response["state"] == [state] and response["iss"] == [base]
    with httpx.Client(timeout=20) as client:
        result = client.post(meta["token_endpoint"], data=dict(
            fields, grant_type="authorization_code", code=response["code"][0],
            code_verifier=verifier,
        ))
        return result.raise_for_status().json()["access_token"]


def prepare(base, oauth):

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
        token = (
            oauth_token(c, base)
            if oauth else c.post("tokens", json={"name": "sdk"}).raise_for_status().json()
        )
    return b, cols, token


async def run():
    base = sys.argv[1]
    transport = sys.argv[2]
    b, cols, token = await asyncio.to_thread(prepare, base, "--oauth" in sys.argv[3:])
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
