"""Standard engine lifecycle: validate_input, check_readiness, execute, validate_output."""

import importlib
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Protocol, runtime_checkable
from uuid import uuid4

from intelligence.registry import load_engines
from intelligence.registry.specs import EngineSpec
from vaidya_contracts import CONTRACT_VERSION, validate
from vaidya_contracts.models import (
    CostUsage,
    EngineError,
    EngineRequest,
    EngineResult,
    EngineRunStatus,
    ErrorCode,
    ExecutionMode,
    Provenance,
)

if TYPE_CHECKING:
    from intelligence.contracts.services import Services

UNIMPLEMENTED_VERSION = "0.0.0"
NO_USAGE = CostUsage(input_tokens=0, output_tokens=0, cost_usd=0, wall_time_ms=0)


class UnknownEngineError(LookupError):
    pass


class InputValidationError(ValueError):
    """Maps to ErrorCode.VALIDATION_FAILED."""


class ResultMismatchError(RuntimeError):
    """The engine returned a result that does not belong to the request."""


@dataclass(frozen=True)
class Readiness:
    ready: bool
    reasons: tuple[str, ...] = ()


@runtime_checkable
class Engine(Protocol):
    """Every engine implements these four steps; callers use run_engine, not execute directly."""

    @property
    def spec(self) -> EngineSpec: ...

    def validate_input(self, request: EngineRequest) -> None:
        """Raise InputValidationError if the request cannot be processed."""

    def check_readiness(self) -> Readiness:
        """Report missing models, data or services without side effects."""

    def execute(self, request: EngineRequest) -> EngineResult: ...

    def validate_output(self, result: EngineResult) -> None:
        """Raise vaidya_contracts.ContractError for output that must be discarded."""


class NotImplementedEngine:
    """Adapter for a specified engine that has no implementation. It never yields findings."""

    def __init__(self, spec: EngineSpec) -> None:
        self._spec = spec

    @property
    def spec(self) -> EngineSpec:
        return self._spec

    def validate_input(self, request: EngineRequest) -> None:
        _validate_envelope(self._spec, request)

    def check_readiness(self) -> Readiness:
        return Readiness(ready=False, reasons=(f"{self._spec.id} has no implementation",))

    def execute(self, request: EngineRequest) -> EngineResult:
        return unavailable_result(
            self._spec,
            request,
            status=EngineRunStatus.NOT_IMPLEMENTED,
            code=ErrorCode.NOT_IMPLEMENTED,
            message=f"{self._spec.name} is specified but not implemented.",
        )

    def validate_output(self, result: EngineResult) -> None:
        validate("EngineResult", result.model_dump(mode="json"))


def unavailable_result(
    spec: EngineSpec,
    request: EngineRequest,
    *,
    status: EngineRunStatus,
    code: ErrorCode,
    message: str,
) -> EngineResult:
    """An explicit refusal: no findings, no confidence, at least one error."""
    now = datetime.now(UTC)
    return EngineResult(
        schema_version=CONTRACT_VERSION,
        workspace_id=request.workspace_id,
        case_id=request.case_id,
        correlation_id=request.correlation_id,
        execution_id=request.execution_id,
        created_at=now,
        provenance=Provenance(
            produced_by=spec.id,
            producer_version=UNIMPLEMENTED_VERSION,
            source_artifact_ids=request.artifact_ids,
            parent_ids=[request.id],
            notes=None,
        ),
        run_id=uuid4(),
        engine_id=spec.id,
        engine_version=UNIMPLEMENTED_VERSION,
        status=status,
        model=None,
        findings=[],
        evidence=[],
        citations=[],
        output=None,
        confidence=None,
        errors=[
            EngineError(
                code=code,
                message=message,
                retryable=False,
                component=spec.id,
                details={"operation": request.operation},
                occurred_at=now,
            )
        ],
        usage=NO_USAGE,
        started_at=now,
        completed_at=now,
        execution_mode=ExecutionMode.UNAVAILABLE,
        limitations=[],
        requires_review=False,
    )


def _validate_envelope(spec: EngineSpec, request: EngineRequest) -> None:
    validate("EngineRequest", request.model_dump(mode="json"))
    if request.engine_id != spec.id:
        raise InputValidationError(f"request for {request.engine_id} sent to {spec.id}")
    if request.operation not in spec.operations:
        raise InputValidationError(f"{spec.id} has no operation {request.operation!r}")


# engine id -> "module:Class". An engine absent here answers NOT_IMPLEMENTED.
IMPLEMENTATIONS: dict[str, str] = {
    "E01": "intelligence.engines.ingestion:IngestionEngine",
    "E02": "intelligence.engines.privacy:PrivacyEngine",
    "E03": "intelligence.engines.document:DocumentEngine",
    "E04": "intelligence.engines.clinical_nlp:ClinicalNLPEngine",
    "E05": "intelligence.engines.normalization:NormalizationEngine",
    "E06": "intelligence.engines.imaging:ImagingEngine",
    "E07": "intelligence.engines.research:ResearchEngine",
    "E08": "intelligence.engines.knowledge_ingestion:KnowledgeIngestionEngine",
    "E09": "intelligence.engines.hybrid_rag:HybridRAGEngine",
    "E10": "intelligence.engines.reranking:RerankingEngine",
    "E11": "intelligence.engines.evidence_graph:EvidenceGraphEngine",
    "E12": "intelligence.engines.citation_integrity:CitationIntegrityEngine",
    "E13": "intelligence.engines.orchestration:OrchestrationEngine",
    "E14": "intelligence.engines.model_routing:ModelRoutingEngine",
    "E15": "intelligence.engines.reasoning:ReasoningEngine",
    "E16": "intelligence.engines.multimodal_fusion:MultimodalFusionEngine",
    "E17": "intelligence.engines.longitudinal:LongitudinalEngine",
    "E18": "intelligence.engines.contradiction:ContradictionEngine",
    "E19": "intelligence.engines.verification:VerificationEngine",
    "E20": "intelligence.engines.uncertainty:UncertaintyEngine",
    "E21": "intelligence.engines.explainability:ExplainabilityEngine",
    "E22": "intelligence.engines.safety:SafetyEngine",
    "E23": "intelligence.engines.evaluation:EvaluationEngine",
    "E24": "intelligence.engines.observability:ObservabilityEngine",
}


def build_engine(engine_id: str, services: "Services | None" = None) -> Engine:
    spec = next((s for s in load_engines() if s.id == engine_id), None)
    if spec is None:
        raise UnknownEngineError(f"unknown engine {engine_id!r}")
    module_name, _, class_name = IMPLEMENTATIONS.get(engine_id, "").partition(":")
    if not module_name:
        return NotImplementedEngine(spec)
    cls = getattr(importlib.import_module(module_name), class_name, None)
    if cls is None:
        return NotImplementedEngine(spec)
    from intelligence.contracts.services import Services

    engine: Engine = cls(services or Services())
    return engine


def get_engine(engine_id: str, services: "Services | None" = None) -> Engine:
    return build_engine(engine_id, services)


def run_engine(request: EngineRequest, services: "Services | None" = None) -> EngineResult:
    """Run the full lifecycle for the engine named in the request."""
    engine = get_engine(request.engine_id, services)
    engine.validate_input(request)
    check = getattr(engine, "check_operation", None)
    readiness = check(request.operation) if check else engine.check_readiness()
    # An engine that is not ready is never executed, so it cannot spend time or money.
    result = engine.execute(request) if readiness.ready else _refusal(engine, request, readiness)
    engine.validate_output(result)
    _check_ownership(request, result)
    return result


def _refusal(engine: Engine, request: EngineRequest, readiness: Readiness) -> EngineResult:
    if type(engine) is NotImplementedEngine:
        return engine.execute(request)
    return unavailable_result(
        engine.spec,
        request,
        status=EngineRunStatus.UNAVAILABLE,
        code=ErrorCode.ENGINE_UNAVAILABLE,
        message="; ".join(readiness.reasons) or f"{engine.spec.name} is not ready.",
    )


def _check_ownership(request: EngineRequest, result: EngineResult) -> None:
    """A result must belong to its request, otherwise data could cross workspaces."""
    fields = ("engine_id", "workspace_id", "case_id", "correlation_id", "execution_id")
    wrong = [f for f in fields if getattr(result, f) != getattr(request, f)]
    wrong += [
        f"findings.{f}"
        for f in ("workspace_id", "case_id")
        if any(getattr(x, f) != getattr(request, f) for x in result.findings)
    ]
    if wrong:
        raise ResultMismatchError(f"{request.engine_id} returned a foreign result: {wrong}")
