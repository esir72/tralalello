from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Kanban", docs_url="/api/docs", openapi_url="/api/openapi.json")

    @app.get("/api/v1/health", tags=["system"])
    async def health() -> dict[str, str]:
        """Report HTTP process liveness."""
        return {"status": "ok"}

    return app
