# Model service

Isolated inference worker for heavy models ([ADR-0002](../docs/decisions/ADR-0002-isolated-inference-workers.md)). Import package: `model_service`. Owner: Claude Code.

**Status: SCAFFOLDED.** It lists validated manifests and refuses every inference request with `MODEL_UNAVAILABLE`. No model, weight or preprocessing code exists.

| Path | Purpose |
| --- | --- |
| `app/` | HTTP service: `GET /health/live`, `GET /v1/models`, `POST /v1/models/{model_id}/infer` |
| `manifests/` | One YAML file per proposed model, validated against the `ModelManifest` contract at startup |
| `inference/`, `preprocessing/`, `validation/` | Planned: model runners, input preparation, input-suitability checks. Created with the first real model (MODEL-001) |

A manifest may become `AVAILABLE` only with a verified licence, checkpoint source and checksum; the contract enforces this.

```bash
uv run uvicorn model_service.app.main:app --port 8001
```
