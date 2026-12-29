"""E06: suitability gate, request to model-service and score to observation mapping."""

from uuid import uuid4

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.build import dump, limitation, now, provenance, record
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.engines.imaging.images import Inspection, inspect
from intelligence.providers.storage.model_client import ModelServiceError
from vaidya_contracts import CONTRACT_VERSION, parse
from vaidya_contracts.models import (
    Artifact,
    ClinicalObservation,
    EngineRequest,
    EngineResult,
    ErrorCode,
    ModelRun,
)

MODEL_ID = "torchxrayvision-densenet121-res224-all"
_MODALITY_REASONS = {"UNSUPPORTED_MODALITY_TAG", "NOT_CHEST", "NOT_FRONTAL"}


class ImagingEngine(BaseEngine):
    engine_id = "E06"

    def operations(self) -> dict[str, Operation]:
        # segment_image (V2) has no model or implementation and stays NOT_IMPLEMENTED.
        return {"check_suitability": self._check, "classify_image": self._classify}

    def check_operation(self, operation: str) -> Readiness:
        if operation in self.operations() and self.services.artifacts is None:
            return Readiness(ready=False, reasons=("No artifact store is configured.",))
        return Readiness(ready=True)

    def execute(self, request: EngineRequest) -> EngineResult:
        result = super().execute(request)
        if result.output and "model_run" in result.output:
            result.output["model_run"]["engine_run_id"] = str(result.run_id)
        return result

    def _inspect(self, request: EngineRequest) -> tuple[Artifact, Inspection]:
        if len(request.artifact_ids) != 1:
            raise InputValidationError("exactly one artifact is required")
        if self.services.artifacts is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No artifact store is configured.")
        try:
            artifact, content = self.services.artifacts.get(
                request.workspace_id, request.artifact_ids[0]
            )
        except KeyError:
            raise EngineFailure(ErrorCode.NOT_FOUND, "Artifact not found.") from None
        if artifact.workspace_id != request.workspace_id or artifact.case_id != request.case_id:
            raise EngineFailure(ErrorCode.NOT_FOUND, "Artifact not found.")
        if artifact.modality.value != "XRAY":
            found = Inspection().reject(
                "UNSUPPORTED_MODALITY_TAG", "The artifact is not declared as an X-ray."
            )
        else:
            found = inspect(content)
        return artifact, found

    def _check(self, request: EngineRequest) -> Outcome:
        artifact, found = self._inspect(request)
        return Outcome(
            output={
                "suitable": not found.reasons,
                "reasons": [{"code": c, "message": m} for c, m in found.reasons],
                "modality": artifact.modality.value,
            },
            limitations=[limitation(c, m) for c, m in found.limitations],
            requires_review=False,
        )

    def _classify(self, request: EngineRequest) -> Outcome:
        artifact, found = self._inspect(request)
        if found.png is None:
            code = (
                ErrorCode.UNSUPPORTED_MODALITY
                if any(c in _MODALITY_REASONS for c, _ in found.reasons)
                else ErrorCode.VALIDATION_FAILED
            )
            raise EngineFailure(code, " ".join(m for _, m in found.reasons))
        client = self.services.model_client
        if client is None:
            raise unavailable(ErrorCode.MODEL_UNAVAILABLE, "No imaging model is available.")
        started = now()
        try:
            inference = client.infer(
                MODEL_ID, found.png, "image/png", "XRAY", request.correlation_id
            )
        except ModelServiceError as exc:
            if exc.code in (ErrorCode.MODEL_OUTPUT_INVALID, ErrorCode.TIMEOUT):
                raise EngineFailure(exc.code, exc.message) from exc
            raise unavailable(exc.code, exc.message) from exc
        run_id = uuid4()
        # record() cannot be used: ModelRun has a field called `model`, like its first parameter.
        run = parse(
            ModelRun,
            {
                "schema_version": CONTRACT_VERSION,
                "id": str(run_id),
                "workspace_id": str(request.workspace_id),
                "case_id": str(request.case_id) if request.case_id else None,
                "correlation_id": str(request.correlation_id),
                "execution_id": str(request.execution_id) if request.execution_id else None,
                "created_at": now().isoformat(),
                "provenance": dump(
                    provenance(
                        self.engine_id,
                        self.version,
                        artifacts=request.artifact_ids,
                        parents=[request.id],
                    )
                ),
                "engine_run_id": str(uuid4()),  # replaced with the result's run_id in execute()
                "model": dump(inference.model),
                "input_sha256": inference.input_sha256,
                "status": "SUCCEEDED",
                "usage": {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_usd": 0,
                    "wall_time_ms": inference.duration_ms,
                },
                "started_at": started.isoformat(),
                "completed_at": now().isoformat(),
                "errors": [],
                "execution_mode": "LIVE",
            },
        )
        limits = [
            limitation("UNCALIBRATED", "The score is not a probability of disease."),
            limitation("NOT_DETECTED_IS_NOT_NORMAL", "Only the model's labels are scored."),
            *(limitation(c, m) for c, m in found.limitations),
        ]
        span = {
            "artifact_id": str(artifact.id),
            "page": None,
            "char_start": None,
            "char_end": None,
            "bounding_box": None,
            "quoted_text": None,
        }
        findings = [
            record(
                ClinicalObservation,
                request,
                self.engine_id,
                self.version,
                category="IMAGING",
                label=label,
                code_system=None,
                code=None,
                quantity=None,
                text_value=f"uncalibrated model_sigmoid_output {score:.4f}",
                assertion="UNKNOWN",  # no evaluated threshold exists
                observed_at=None,
                source_spans=[span],
                model_run_id=str(run_id),
                confidence=None,
                readability="READABLE",
                execution_mode="LIVE",
                limitations=[dump(x) for x in limits],
                requires_review=True,
            )
            for label, score in inference.scores
        ]
        return Outcome(
            findings=findings,
            output={
                "model_run": dump(run),
                "scores": [
                    {"label": label, "score": score, "observation_id": str(o.id)}
                    for (label, score), o in zip(inference.scores, findings, strict=True)
                ],
            },
            limitations=limits,
            model=inference.model,
        )
