ARG DEPLOY_PYTHON_BASE_IMAGE=python:3.14-slim
FROM ${DEPLOY_PYTHON_BASE_IMAGE}

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
        gosu \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

COPY pyproject.toml uv.lock ./

RUN uv sync --locked --no-dev --no-install-project

COPY data ./data
COPY html ./html
COPY radp ./radp

RUN uv sync --locked --no-dev --no-editable

RUN mkdir -p /app/data/exports /app/logs

COPY docker/entrypoint.sh /usr/local/bin/radp-entrypoint

RUN chmod 0755 /usr/local/bin/radp-entrypoint

ARG RADP_RUNTIME_PORT=9000
ENV RADP_RUNTIME_PORT=${RADP_RUNTIME_PORT}
EXPOSE ${RADP_RUNTIME_PORT}

# Docker Engine 25+ supports fast checks *during startup* independently of
# the low-frequency idle health-check interval. Keep probe traffic out of
# routine access logs without sacrificing readiness at startup.
HEALTHCHECK --interval=30m --start-interval=10s --start-period=2m --timeout=5s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${RADP_RUNTIME_PORT}/health/ready" || exit 1

ENTRYPOINT ["/usr/local/bin/radp-entrypoint"]

CMD ["sh", "-c", "exec /app/.venv/bin/uvicorn radp.interfaces.api.main:app --host 0.0.0.0 --port \"$RADP_RUNTIME_PORT\""]
