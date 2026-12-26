FROM python:3.13-slim-trixie AS build
WORKDIR /app
RUN pip install --no-cache-dir uv==0.13.6
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

FROM build AS tests
RUN uv sync --locked
COPY src src
COPY tests tests
USER 10001:10001
CMD [".venv/bin/pytest", "-p", "no:cacheprovider", "-q"]

FROM python:3.13-slim-trixie AS runtime
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONDONTWRITEBYTECODE=1
COPY --from=build /app/.venv .venv
COPY alembic.ini .
COPY migrations migrations
COPY src src
USER 10001:10001
CMD [".venv/bin/uvicorn", "kanban.main:create_app", "--factory", "--no-access-log", "--host", "0.0.0.0", "--port", "8000"]
