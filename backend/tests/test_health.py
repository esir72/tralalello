from secrets import token_hex

import httpx
import pytest
from pydantic import SecretStr

from kanban.bootstrap.config import Settings
from kanban.main import create_app


@pytest.mark.asyncio
async def test_liveness_and_unavailable_database(capsys: pytest.CaptureFixture[str]) -> None:
    secret = token_hex()
    settings = Settings(db_host="127.0.0.1", db_port=1, db_password=SecretStr(secret))
    app = create_app(settings)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client,
    ):
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
        failed = await client.get("/api/v1/ready", params={"token": secret})
        assert failed.status_code == 503
        assert failed.json()["code"] == "service_unavailable"
        logs = capsys.readouterr().out
        assert failed.headers["x-request-id"] in logs
        assert secret not in logs + failed.text + repr(settings)
