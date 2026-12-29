"""Standard engine lifecycle: validate_input, check_readiness, execute, validate_output."""

from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from typing import Protocol, runtime_checkable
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

UNIMPLEMENTED_VERSION = "0.0.0"
NO_USAGE = CostUsage(input_tokens=0, output_tokens=0, cost_usd=0, wall_time_ms=0)


class UnknownEngineError(LookupError):
    pass


class InputValidationError(ValueError):
    """Maps to ErrorCode.VALIDATION_FAILED."""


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
        now = datetime.now(UTC)
        return EngineResult(
            schema_version=CONTRACT_VERSION,
            workspace_id=request.workspace_id,
            case_id=request.case_id,
            correlation_id=request.correlation_id,
            execution_id=request.execution_id,
            created_at=now,
            provenance=Provenance(
                produced_by=self._spec.id,
                producer_version=UNIMPLEMENTED_VERSION,
                source_artifact_ids=request.artifact_ids,
                parent_ids=[request.id],
                notes=None,
            ),
            run_id=uuid4(),
            engine_id=self._spec.id,
            engine_version=UNIMPLEMENTED_VERSION,
            status=EngineRunStatus.NOT_IMPLEMENTED,
            model=None,
            findings=[],
            evidence=[],
            citations=[],
            output=None,
            confidence=None,
            errors=[
                EngineError(
                    code=ErrorCode.NOT_IMPLEMENTED,
                    message=f"{self._spec.name} is specified but not implemented.",
                    retryable=False,
                    component=self._spec.id,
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

    def validate_output(self, result: EngineResult) -> None:
        validate("EngineResult", result.model_dump(mode="json"))


def _validate_envelope(spec: EngineSpec, request: EngineRequest) -> None:
    validate("EngineRequest", request.model_dump(mode="json"))
    if request.engine_id != spec.id:
        raise InputValidationError(f"request for {request.engine_id} sent to {spec.id}")
    if request.operation not in spec.operations:
        raise InputValidationError(f"{spec.id} has no operation {request.operation!r}")


@lru_cache
def _engines() -> dict[str, Engine]:
    # Replace the adapter here when an engine gets a real implementation.
    return {spec.id: NotImplementedEngine(spec) for spec in load_engines()}


def get_engine(engine_id: str) -> Engine:
    try:
        return _engines()[engine_id]
    except KeyError:
        raise UnknownEngineError(f"unknown engine {engine_id!r}") from None


def run_engine(request: EngineRequest) -> EngineResult:
    """Run the full lifecycle for the engine named in the request."""
    engine = get_engine(request.engine_id)
    engine.validate_input(request)
    # Readiness is a query for schedulers and /capabilities; an engine that is not ready must
    # itself return an explicit UNAVAILABLE or NOT_IMPLEMENTED result from execute.
    result = engine.execute(request)
    engine.validate_output(result)
    if (
        not engine.check_readiness().ready
        and result.execution_mode is not ExecutionMode.UNAVAILABLE
    ):
        raise RuntimeError(f"{request.engine_id} is not ready but claims to have executed")
    return result
