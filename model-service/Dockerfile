# Build from the repository root: docker build -f model-service/Dockerfile .
# Contains no model weights and no ML framework; both arrive with MODEL backlog tasks.
FROM python:3.11-slim AS build
RUN pip install --no-cache-dir uv==0.11.32
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /src
COPY pyproject.toml uv.lock ./
COPY packages/shared-contracts packages/shared-contracts
COPY intelligence intelligence
COPY backend backend
COPY model-service model-service
RUN uv sync --frozen --no-dev --no-editable --package vaidya-model-service

FROM python:3.11-slim
RUN useradd --system --uid 10001 --no-create-home vaidya
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --from=build /opt/venv /opt/venv
USER vaidya
EXPOSE 8001
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8001/health/live', timeout=4)"]
CMD ["uvicorn", "model_service.app.main:app", "--host", "0.0.0.0", "--port", "8001", "--no-server-header"]
