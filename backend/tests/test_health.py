from secrets import token_hex

import httpx
import pytest
from pydantic import SecretStr, ValidationError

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


def test_public_issuer_with_port() -> None:
    secret = SecretStr(token_hex())
    settings = Settings(public_host="192.0.2.1:8180", db_password=secret)
    assert settings.issuer == "https://192.0.2.1:8180"
    for host in ("example.org:0", "example.org:65536", "example.org:80/path", "localhost:80"):
        with pytest.raises(ValidationError):
            Settings(public_host=host, db_password=secret)
