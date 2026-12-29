"""Isolated inference worker. No model is integrated yet, so every inference request is refused."""

from fastapi import FastAPI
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
    async def infer(model_id: str) -> JSONResponse:
        # SAFE-01: an explicit error, never a fallback. The input is not read.
        if model_id not in manifests:
            return _error(404, ErrorCode.NOT_FOUND, "Unknown model.")
        return _error(503, ErrorCode.MODEL_UNAVAILABLE, "No validated checkpoint is installed.")

    return app


def _error(status: int, code: ErrorCode, message: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code.value, "message": message}}, status_code=status)


app = create_app()
