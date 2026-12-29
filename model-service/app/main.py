"""Isolated inference worker. No model is integrated yet, so every inference request is refused."""

import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from vaidya_contracts.models import ErrorCode, ModelManifest

from .registry import load_manifests


def create_app() -> FastAPI:
    manifests = {m.model_id: m for m in load_manifests()}
    app = FastAPI(title="Vaidya AI model service", version="0.1.0")

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/models")
    async def models() -> list[ModelManifest]:
        return list(manifests.values())

    @app.post("/v1/models/{model_id}/infer")
    async def infer(model_id: str, request: Request) -> JSONResponse:
        # SAFE-01: an explicit error, never a fallback. The input is not read.
        if model_id not in manifests:
            return _error(request, 404, ErrorCode.NOT_FOUND, "Unknown model.")
        return _error(
            request, 503, ErrorCode.MODEL_UNAVAILABLE, "No validated checkpoint is installed."
        )

    return app


def _error(request: Request, status: int, code: ErrorCode, message: str) -> JSONResponse:
    try:
        correlation_id = str(uuid.UUID(request.headers.get("x-correlation-id", "")))
    except ValueError:
        correlation_id = str(uuid.uuid4())
    body: dict[str, object] = {
        "code": code.value,
        "message": message,
        "correlation_id": correlation_id,
        "details": {},
    }
    return JSONResponse({"error": body}, status_code=status)


app = create_app()
