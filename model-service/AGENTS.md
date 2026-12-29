# model-service — Claude Code

Root rules: [AGENTS.md](../AGENTS.md). Specifications: [MODEL_REGISTRY.md](../docs/intelligence/MODEL_REGISTRY.md), [MEDICAL_IMAGING.md](../docs/intelligence/MEDICAL_IMAGING.md).

- The import package is `model_service`. Use relative imports inside it, because the directory name has a hyphen.
- One manifest per model in `manifests/`. Unverified facts are `null` and listed in `pending_validation`. `AVAILABLE` needs a verified licence, source and checksum.
- Never commit weights. Load only after the SHA-256 matches; never download at request time.
- Missing checkpoint: `MODEL_UNAVAILABLE`. Unsupported input: `UNSUPPORTED_MODALITY`. Malformed output: `MODEL_OUTPUT_INVALID`.
- No database access, no provider credentials and no internet access at run time.
- Heavy dependencies (PyTorch, MONAI) belong to this package only.
