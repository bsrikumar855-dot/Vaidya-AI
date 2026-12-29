"""Loads model manifests. An invalid manifest stops the service at startup."""

from pathlib import Path

import yaml

from vaidya_contracts import parse
from vaidya_contracts.models import ModelManifest

MANIFEST_DIR = Path(__file__).resolve().parents[1] / "manifests"


def load_manifests(directory: Path = MANIFEST_DIR) -> list[ModelManifest]:
    manifests = [
        parse(ModelManifest, yaml.safe_load(path.read_text("utf-8")))
        for path in sorted(directory.glob("*.yaml"))
    ]
    ids = [m.model_id for m in manifests]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate model_id in manifests")
    return manifests
