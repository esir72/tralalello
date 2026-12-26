FROM python:3.13-slim-trixie
WORKDIR /app
RUN pip install --no-cache-dir uv==0.13.6
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY server.py .
USER 10001:10001
CMD [".venv/bin/python","server.py","--http"]
