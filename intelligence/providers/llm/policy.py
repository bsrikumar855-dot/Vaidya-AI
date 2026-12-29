"""Data-class gate for external providers. Fails closed: unknown data never leaves."""

from typing import Any

from intelligence.contracts.services import Services
from vaidya_contracts.models import EngineRequest

EXTERNAL_DATA_CLASSES = ("SYNTHETIC", "DEIDENTIFIED")


def external_refusal(provider: Any, request: EngineRequest, services: Services) -> str | None:
    """Why this provider may not receive this request's data, or None if it may.

    The class comes from payload["data_classification"] and from every referenced artifact.
    All of them must be permitted and at least one must be present.
    """
    if not provider.external:
        return None
    if not request.allow_external_providers:
        return "The request does not allow external providers."
    classes: list[str] = []
    if "data_classification" in request.payload:
        classes.append(str(request.payload["data_classification"]))
    for artifact_id in request.artifact_ids:
        try:
            if services.artifacts is None:
                raise KeyError(artifact_id)
            artifact, _ = services.artifacts.get(request.workspace_id, artifact_id)
            classes.append(artifact.data_classification.value)
        except KeyError:
            classes.append("UNCLASSIFIED")
    if not classes or any(c not in EXTERNAL_DATA_CLASSES for c in classes):
        return "External providers accept only data classified SYNTHETIC or DEIDENTIFIED."
    return None
