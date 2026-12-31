"""E14: pick a permitted model for a task and record why. Nothing is ever substituted.

Policy, in code so it is versioned with the engine: "generation" and "verification" go to the
configured LLM of that role; every other task needs an AVAILABLE local model manifest. Among
local manifests any AVAILABLE one declaring the task and modality is permitted; passing over an
unavailable candidate is a fallback and is logged.
"""

from pathlib import Path
from typing import Any

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.engine import InputValidationError
from intelligence.contracts.services import Services
from intelligence.providers.llm.policy import external_refusal
from intelligence.registry import ModelUnavailableError, load_manifests, require_model
from vaidya_contracts.models import (
    EngineRequest,
    EngineRunStatus,
    ErrorCode,
    Modality,
    ModelReference,
)

POLICY_VERSION = "routing-1.0.0"
LLM_TASKS = {"generation": "generator", "verification": "verifier"}
LLM_MODALITIES = {"DOCUMENT", "CLINICAL_TEXT", "STRUCTURED"}
MANIFEST_DIR = Path(__file__).resolve().parents[3] / "model-service" / "manifests"


def same_model(a: str, b: str) -> bool:
    """Compare model ids ignoring case and a provider prefix such as "openai/"."""
    return a.casefold().rsplit("/", 1)[-1] == b.casefold().rsplit("/", 1)[-1]


class ModelRoutingEngine(BaseEngine):
    engine_id = "E14"

    def __init__(self, services: Services, manifest_dir: Path = MANIFEST_DIR) -> None:
        super().__init__(services)
        self.manifest_dir = manifest_dir

    def operations(self) -> dict[str, Operation]:
        return {"select_model": self.select_model}

    def select_model(self, request: EngineRequest) -> Outcome:
        task, modality = request.payload.get("task"), request.payload.get("modality")
        if not isinstance(task, str) or modality not in {m.value for m in Modality}:
            raise InputValidationError("payload needs a task and a known modality")
        skipped: list[str] = []
        if task in LLM_TASKS:
            model, reason = self._llm(request, task, str(modality))
        else:
            model, reason, skipped = self._local(task, str(modality))
        decision: dict[str, Any] = {
            "task": task,
            "modality": modality,
            "policy_version": POLICY_VERSION,
            "reason": reason,
            "skipped_models": skipped,
            "allow_external_providers": request.allow_external_providers,
            "data_classification": request.payload.get("data_classification"),
        }
        if skipped:
            self.services.emit(
                "model_fallback",
                {
                    "task": task,
                    "selected": model.model_id,
                    "skipped": skipped,
                    "policy_version": POLICY_VERSION,
                    "correlation_id": str(request.correlation_id),
                },
            )
        return Outcome(
            output={"model": model.model_dump(mode="json"), "decision": decision}, model=model
        )

    def _llm(self, request: EngineRequest, task: str, modality: str) -> tuple[ModelReference, str]:
        role = LLM_TASKS[task]
        provider = getattr(self.services, role)
        if modality not in LLM_MODALITIES:
            raise unavailable(ErrorCode.MODEL_UNAVAILABLE, f"No {task} model accepts {modality}.")
        if provider is None:
            raise unavailable(ErrorCode.MODEL_UNAVAILABLE, f"No {role} provider is configured.")
        if refusal := external_refusal(provider, request, self.services):
            raise EngineFailure(ErrorCode.FORBIDDEN, refusal, EngineRunStatus.UNAVAILABLE)
        generator = self.services.generator
        if role == "verifier" and generator and same_model(generator.model, provider.model):
            raise unavailable(
                ErrorCode.MODEL_UNAVAILABLE, "The verifier must be a different model."
            )
        model = ModelReference(
            model_id=provider.model,
            version=provider.model,
            checksum_sha256=None,
            provider=provider.name,
        )
        return model, f"configured {role} provider"

    def _local(self, task: str, modality: str) -> tuple[ModelReference, str, list[str]]:
        manifests = load_manifests(self.manifest_dir)
        unmet = []
        skipped = []
        for model_id, manifest in sorted(manifests.items()):
            if task not in manifest.tasks or modality not in [m.value for m in manifest.modalities]:
                continue
            try:
                require_model(manifests, model_id)
            except ModelUnavailableError as exc:
                unmet.append(str(exc))
                skipped.append(model_id)
                continue
            model = ModelReference(
                model_id=model_id,
                version=str(manifest.version),
                checksum_sha256=manifest.checksum_sha256,
                provider="local",
            )
            return model, "first available manifest by model id", skipped
        detail = "; ".join(unmet) or "no manifest declares this task and modality"
        raise unavailable(ErrorCode.MODEL_UNAVAILABLE, f"No model for {task}/{modality}: {detail}")
