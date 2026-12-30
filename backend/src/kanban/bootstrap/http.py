from time import perf_counter
from uuid import uuid4

import structlog
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.middleware.base import RequestResponseEndpoint

from kanban.modules.identity.domain import Conflict, Forbidden, Unauthorized
from kanban.shared.errors import ApplicationError, Unavailable

logger = structlog.get_logger()


class ErrorResponse(BaseModel):
    code: str
    message: str


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content=ErrorResponse(code=code, message=message).model_dump()
    )


def configure_http(app: FastAPI) -> None:
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.PrintLoggerFactory(),
    )

    @app.exception_handler(ApplicationError)
    async def application_error(request: Request, exc: ApplicationError) -> Response:
        return error(
            next(
                (
                    status
                    for cls, status in [
                        (Unavailable, 503),
                        (Unauthorized, 401),
                        (Forbidden, 403),
                        (Conflict, 409),
                    ]
                    if isinstance(exc, cls)
                ),
                400,
            ),
            exc.code,
            exc.message,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError) -> Response:
        return error(422, "invalid_request", "Проверьте параметры запроса.")

    @app.middleware("http")
    async def access_log(request: Request, call_next: RequestResponseEndpoint) -> Response:
        if (
            request.method not in {"GET", "HEAD", "OPTIONS"}
            and request.url.path != "/api/v1/oauth/token"
            and request.headers.get("X-Kanban") != "web"
            and (not request.headers.get("authorization") or "/auth/" in request.url.path)
        ):
            return error(403, "csrf", "Требуется заголовок X-Kanban.")
        started = perf_counter()
        request_id = uuid4().hex
        with structlog.contextvars.bound_contextvars(request_id=request_id):
            try:
                response = await call_next(request)
            except Exception as exc:
                logger.error("request_failed", exception_type=type(exc).__name__)
                response = error(500, "internal_error", "Внутренняя ошибка сервера.")
            response.headers["X-Request-ID"] = request_id
            # Log the route template only. URLs, headers and bodies can contain secrets.
            route = getattr(request.scope.get("route"), "path", "unknown")
            if response.status_code >= 400 or route not in {"/api/v1/health", "/api/v1/ready"}:
                logger.info(
                    "request",
                    method=request.method,
                    route=route,
                    status=response.status_code,
                    duration_ms=round((perf_counter() - started) * 1000, 2),
                )
            return response
