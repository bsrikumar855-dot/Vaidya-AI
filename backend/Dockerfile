# Build from the repository root: docker build -f backend/Dockerfile .
FROM python:3.11-slim AS build
RUN pip install --no-cache-dir uv==0.11.32
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /src
# uv needs every workspace member to resolve the lock file, but installs only the backend's.
COPY pyproject.toml uv.lock ./
COPY packages/shared-contracts packages/shared-contracts
COPY intelligence intelligence
COPY model-service model-service
COPY backend backend
RUN uv sync --frozen --no-dev --no-editable --package vaidya-backend

FROM python:3.11-slim
RUN useradd --system --uid 10001 --no-create-home vaidya
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --from=build /opt/venv /opt/venv
# Alembic reads its configuration and scripts from the working directory.
COPY backend/alembic.ini /srv/backend/
COPY backend/migrations /srv/backend/migrations
WORKDIR /srv/backend
USER vaidya
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/v1/health/live', timeout=4)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-server-header", "--no-access-log"]
