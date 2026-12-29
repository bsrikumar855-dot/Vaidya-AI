"""Isolated inference worker. A model runs only when its manifest is AVAILABLE and verified."""

import asyncio
import hashlib
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from vaidya_contracts.models import ErrorCode, ModelManifest, ModelManifestAvailability

from .errors import ModelError
from .inference import ModelRunner
from .registry import MANIFEST_DIR, load_manifests

PROVIDER = "vaidya-model-service"
MEDIA_TYPES = ("image/png", "image/jpeg")
MAX_INPUT_BYTES = 50 * 1024 * 1024
TIMEOUT_S = 60.0
_STATUS = {
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.PAYLOAD_TOO_LARGE: 413,
    ErrorCode.UNSUPPORTED_MEDIA_TYPE: 415,
    ErrorCode.UNSUPPORTED_MODALITY: 422,
    ErrorCode.VALIDATION_FAILED: 422,
    ErrorCode.MODEL_UNAVAILABLE: 503,
    ErrorCode.MODEL_CHECKSUM_MISMATCH: 503,
    # No HTTP status is assigned in ERROR_CODES.md: the upstream model returned a bad answer.
    ErrorCode.MODEL_OUTPUT_INVALID: 502,
    ErrorCode.TIMEOUT: 504,
}


def create_app(
    manifest_dir: Path = MANIFEST_DIR,
    runner: ModelRunner | None = None,
    *,
    max_input_bytes: int = MAX_INPUT_BYTES,
    timeout_s: float = TIMEOUT_S,
) -> FastAPI:
    manifests = {m.model_id: m for m in load_manifests(manifest_dir)}
    if runner is None:
        weights = os.environ.get("MODEL_WEIGHTS_DIR")
        runner = ModelRunner(Path(weights) if weights else None)
    app = FastAPI(title="Vaidya AI model service", version="0.1.0")

    @app.get("/health/live")
    async def live() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/models")
    async def models() -> list[ModelManifest]:
        return list(manifests.values())

    @app.post("/v1/models/{model_id}/infer")
    async def infer(model_id: str, request: Request) -> JSONResponse:
        manifest = manifests.get(model_id)
        if manifest is None:
            return _error(request, ErrorCode.NOT_FOUND, "Unknown model.")
        try:
            # SAFE-01: an explicit error, never a fallback. The input is not read.
            if manifest.availability is not ModelManifestAvailability.AVAILABLE:
                raise ModelError(
                    ErrorCode.MODEL_UNAVAILABLE, "No validated checkpoint is installed."
                )
            modality = request.headers.get("x-modality", "")
            if modality not in [m.value for m in manifest.modalities]:
                raise ModelError(ErrorCode.UNSUPPORTED_MODALITY, "Modality is not supported.")
            media_type = request.headers.get("content-type", "").split(";")[0].strip()
            if media_type not in MEDIA_TYPES:
                raise ModelError(ErrorCode.UNSUPPORTED_MEDIA_TYPE, "Send a PNG or JPEG image.")
            content = bytearray()
            async for chunk in request.stream():
                content += chunk
                if len(content) > max_input_bytes:
                    raise ModelError(ErrorCode.PAYLOAD_TOO_LARGE, "The input is too large.")
            body = bytes(content)
            started = time.monotonic()
            try:
                scores = await asyncio.wait_for(
                    asyncio.to_thread(runner.infer, manifest, body, timeout_s), timeout_s
                )
            except TimeoutError as exc:
                raise ModelError(ErrorCode.TIMEOUT, "Inference exceeded its time limit.") from exc
        except ModelError as exc:
            return _error(request, exc.code, exc.message)
        return JSONResponse(
            {
                "model": {
                    "model_id": manifest.model_id,
                    "version": manifest.version,
                    "checksum_sha256": manifest.checksum_sha256.root
                    if manifest.checksum_sha256
                    else None,
                    "provider": PROVIDER,
                },
                "input_sha256": hashlib.sha256(body).hexdigest(),
                "scores": [{"label": label, "score": score} for label, score in scores],
                "duration_ms": int((time.monotonic() - started) * 1000),
            }
        )

    return app


def _error(request: Request, code: ErrorCode, message: str) -> JSONResponse:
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
    return JSONResponse({"error": body}, status_code=_STATUS.get(code, 500))


app = create_app()
