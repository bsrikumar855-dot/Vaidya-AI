"""Model manifest loading. A model that is not AVAILABLE can never be resolved (SAFE-01)."""

from pathlib import Path

import yaml

from vaidya_contracts import parse
from vaidya_contracts.models import ModelManifest, ModelManifestAvailability


class ModelUnavailableError(LookupError):
    """Maps to ErrorCode.MODEL_UNAVAILABLE. Callers must surface it, not substitute a model."""


def load_manifests(directory: Path) -> dict[str, ModelManifest]:
    """Read every manifest; an invalid or duplicated manifest is an error, never skipped."""
    manifests: dict[str, ModelManifest] = {}
    for path in sorted(directory.glob("*.yaml")):
        manifest = parse(ModelManifest, yaml.safe_load(path.read_text("utf-8")))
        if manifest.model_id != path.stem or manifest.model_id in manifests:
            raise ValueError(f"{path.name}: model_id must be unique and equal the file name")
        manifests[manifest.model_id] = manifest
    return manifests


def require_model(manifests: dict[str, ModelManifest], model_id: str) -> ModelManifest:
    manifest = manifests.get(model_id)
    if manifest is None:
        raise ModelUnavailableError(f"{model_id} is not registered")
    if manifest.availability is not ModelManifestAvailability.AVAILABLE:
        pending = ", ".join(manifest.pending_validation) or "readiness conditions"
        raise ModelUnavailableError(f"{model_id} is unavailable; pending: {pending}")
    return manifest
