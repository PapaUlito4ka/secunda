FROM ghcr.io/astral-sh/uv:python3.10-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock alembic.ini /app/
COPY app /app/app
COPY tests /app/tests
COPY alembic /app/alembic

RUN uv sync --no-dev --frozen --no-install-project

ENV PATH="/app/.venv/bin:$PATH"

CMD ["uv", "run", "alembic", "upgrade", "head"]

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
