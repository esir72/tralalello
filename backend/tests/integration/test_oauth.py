import os
from base64 import urlsafe_b64encode
from hashlib import sha256
from secrets import token_hex, token_urlsafe
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest

from kanban.bootstrap.config import Settings
from kanban.main import create_app

pytestmark = pytest.mark.skipif(os.getenv("RUN_DB_TESTS") != "1", reason="isolated database")


@pytest.mark.asyncio
@pytest.mark.parametrize("native", [False, True], ids=["chatgpt", "codex"])
async def test_oauth(native: bool) -> None:
    settings = Settings(public_host="tasks.example.org")
    assert settings.db_name == "kanban_test"
    app = create_app(settings)
    host = "https://tasks.example.org"
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=host) as c,
    ):
        for suffix in ["", "/mcp"]:
            resource = (await c.get("/.well-known/oauth-protected-resource" + suffix)).json()
            assert resource["resource"] == host + "/mcp"
            assert resource["authorization_servers"] == [host]
        meta = (await c.get("/.well-known/oauth-authorization-server")).json()
        assert meta["issuer"] == host and meta["code_challenge_methods_supported"] == ["S256"]
        assert meta["client_id_metadata_document_supported"]
        web = {"X-Kanban": "web", "Origin": host}
        body = dict(email=token_hex(8) + "@example.org", password=token_hex(), name="Demo")
        assert (await c.post("/api/v1/auth/register", json=body, headers=web)).status_code == 201
        uid = (await c.get("/api/v1/auth/me")).json()["id"]
        verifier = token_urlsafe(48)
        challenge = urlsafe_b64encode(sha256(verifier.encode()).digest()).decode().rstrip("=")
        web_pair = (
            "https://chatgpt.com/oauth/client.json",
            "https://chatgpt.com/connector_platform_oauth_redirect",
        )
        local_pair = (
            "https://chatgpt.com/oauth/codex/client.json",
            "http://127.0.0.1:53261/callback",
        )
        client, callback = local_pair if native else web_pair
        other_client, other_callback = web_pair if native else local_pair
        auth = dict(
            response_type="code",
            client_id=client,
            redirect_uri=callback,
            resource=host + "/mcp",
            state=token_urlsafe(),
            code_challenge=challenge,
            code_challenge_method="S256",
            scope="mcp",
        )
        consent = "/api/v1/oauth/consent"
        decision = dict(user_id=uid, allow=True, query=urlencode(auth))
        assert (await c.post(consent, json=decision)).status_code == 403
        for field in ("client_id", "redirect_uri"):
            bad = dict(decision, query=urlencode({**auth, field: "https://other.invalid"}))
            assert (await c.post(consent, json=bad, headers=web)).status_code == 400
        for invalid in [
            other_callback,
            "http://localhost.evil.invalid:1234/callback",
            "http://127.0.0.1:65536/callback",
            "http://127.0.0.1:4567/callback?x=1",
            "http://localhost:4321/other",
            "http://localhost@evil.invalid/callback",
        ]:
            bad = dict(decision, query=urlencode(dict(auth, redirect_uri=invalid)))
            assert (await c.post(consent, json=bad, headers=web)).status_code == 400
        for field, value, error in [
            ("resource", host, "invalid_target"),
            ("code_challenge_method", "plain", "invalid_request"),
            ("scope", "admin", "invalid_scope"),
        ]:
            bad = dict(decision, query=urlencode({**auth, field: value}))
            result = (await c.post(consent, json=bad, headers=web)).json()
            assert "error=" + error in result["redirect"] and "code=" not in result["redirect"]
        denied = (await c.post(consent, json=dict(decision, allow=False), headers=web)).json()
        assert "error=access_denied" in denied["redirect"]
        assert "iss=" in denied["redirect"]
        endpoint = meta["token_endpoint"]
        for replay in (True, False):
            response = await c.post(consent, json=decision, headers=web)
            url = response.json()["redirect"]
            assert url.startswith(callback + "?")
            q = parse_qs(urlsplit(url).query)
            assert q["state"] == [auth["state"]] and q["iss"] == [host]
            fields = dict(
                grant_type="authorization_code",
                code=q["code"][0],
                code_verifier=verifier,
                redirect_uri=callback,
                client_id=client,
                resource=host + "/mcp",
            )
            for key, wrong in [
                ("code_verifier", token_urlsafe(48)),
                ("resource", host),
                ("client_id", "other"),
                ("redirect_uri", host),
            ]:
                assert (await c.post(endpoint, data={**fields, key: wrong})).status_code == 400
            wrong_client = dict(fields, client_id=other_client, redirect_uri=other_callback)
            assert (await c.post(endpoint, data=wrong_client)).status_code == 400
            if native:
                wrong_port = dict(fields, redirect_uri="http://127.0.0.1:53262/callback")
                assert (await c.post(endpoint, data=wrong_port)).status_code == 400
            issued = await c.post(endpoint, data=fields)
            assert issued.status_code == 200 and issued.headers["cache-control"] == "no-store"
            assert (await c.post(endpoint, data=fields)).status_code == 400
            tokens = issued.json()
            bearer = {"Authorization": "Bearer " + tokens["access_token"]}
            assert (await c.get("/api/v1/boards", headers=bearer)).status_code == 200
            assert (await c.get("/api/v1/tokens", headers=bearer)).status_code == 403
            assert (await c.post(consent, json=decision, headers=bearer)).status_code == 403
            assert (await c.get("/api/v1/notifications", headers=bearer)).status_code == 403
            refresh = dict(
                grant_type="refresh_token", client_id=client, refresh_token=tokens["refresh_token"]
            )
            wrong_refresh = dict(refresh, client_id=other_client)
            assert (await c.post(endpoint, data=wrong_refresh)).status_code == 400
            new = (await c.post(endpoint, data=refresh)).json()
            assert (await c.get("/api/v1/auth/me", headers=bearer)).status_code == 401
            current = {"Authorization": "Bearer " + new["access_token"]}
            assert (await c.get("/api/v1/auth/me", headers=current)).status_code == 200
            if replay:
                assert (await c.post(endpoint, data=refresh)).status_code == 400
            else:
                grants = (await c.get("/api/v1/tokens")).json()
                name = "Codex · MCP" if native else "ChatGPT · MCP"
                assert len(grants) == 1 and grants[0]["name"] == name
                assert (await c.delete("/api/v1/tokens/" + grants[0]["id"], headers=web)).is_success
            assert (await c.get("/api/v1/auth/me", headers=current)).status_code == 401
            assert (
                await c.post(endpoint, data=dict(refresh, refresh_token=new["refresh_token"]))
            ).status_code == 400
