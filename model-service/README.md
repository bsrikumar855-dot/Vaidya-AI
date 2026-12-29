# Model service

Isolated inference worker for heavy models ([ADR-0002](../docs/decisions/ADR-0002-isolated-inference-workers.md)). Import package: `model_service`. Owner: Claude Code.

**Status: PARTIAL.** The verified loader, chest X-ray preprocessing and inference endpoint are tested with a synthetic ONNX graph. No medical model or weight is installed and every manifest is `UNAVAILABLE`, so every real request is refused with `MODEL_UNAVAILABLE`.

| Path | Purpose |
| --- | --- |
| `app/` | HTTP service: `GET /health/live`, `GET /v1/models`, `POST /v1/models/{model_id}/infer` |
| `manifests/` | One YAML file per proposed model, validated against the `ModelManifest` contract at startup |
| `app/inference.py`, `app/preprocessing.py` | ONNX runner with SHA-256 verification, size and time limits; chest X-ray preprocessing (upstream parity not yet verified) |
| `inference/`, `preprocessing/`, `validation/` | Notes only. Input-suitability checks run in E06, before pixels leave the worker |

A manifest may become `AVAILABLE` only with a verified licence, checkpoint source and checksum; the contract enforces this.

## Inference request

Body: PNG or JPEG bytes. Headers: `content-type`, `x-modality` (must be in the manifest), optional `x-correlation-id`. A checkpoint is read from `$MODEL_WEIGHTS_DIR/<model_id>.onnx`; only ONNX is loaded. The client is `intelligence/providers/storage/model_client.py`.

The runtime packages (`onnxruntime`, `numpy`, `pillow`) are not yet dependencies of this package or its image.

```bash
uv run uvicorn model_service.app.main:app --port 8001
```
