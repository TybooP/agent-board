FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/server \
    UV_COMPILE_BYTECODE=1 \
    HOME=/home/board

RUN apt-get update \
    && apt-get install -y --no-install-recommends git ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --home-dir /home/board board

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./
COPY plugin/pyproject.toml ./plugin/pyproject.toml

RUN uv venv && uv sync --only-group server --frozen --no-install-workspace

COPY server ./server

RUN /app/.venv/bin/python -m compileall -q server

USER board

CMD ["/app/.venv/bin/uvicorn", "run:app", "--host", "0.0.0.0", "--port", "8080", "--proxy-headers", "--forwarded-allow-ips=*"]
