"""Base class for implemented engines: operation dispatch, result envelopes and failures."""

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, ClassVar
from uuid import uuid4

from intelligence.contracts.build import error, now, provenance
from intelligence.contracts.engine import InputValidationError, Readiness, _validate_envelope
from intelligence.contracts.services import Services
from intelligence.registry import load_engines
from intelligence.registry.specs import EngineSpec
from vaidya_contracts import CONTRACT_VERSION, validate
from vaidya_contracts.models import (
    Citation,
    ClinicalObservation,
    CostUsage,
    EngineRequest,
    EngineResult,
    EngineRunStatus,
    ErrorCode,
    EvidenceChunk,
    ExecutionMode,
    Limitation,
    ModelReference,
)


class EngineFailure(Exception):
    """Raised inside an operation; becomes an explicit FAILED, ABSTAINED or UNAVAILABLE result."""

    def __init__(
        self,
        code: ErrorCode,
        message: str,
        status: EngineRunStatus = EngineRunStatus.FAILED,
        *,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code, self.message, self.status, self.retryable = code, message, status, retryable


def unavailable(code: ErrorCode, message: str) -> EngineFailure:
    return EngineFailure(code, message, EngineRunStatus.UNAVAILABLE)


def abstain(code: ErrorCode, message: str) -> EngineFailure:
    return EngineFailure(code, message, EngineRunStatus.ABSTAINED)


@dataclass
class Outcome:
    """What an operation produced. PARTIAL must name what is missing in limitations or errors."""

    findings: list[ClinicalObservation] = field(default_factory=list)
    evidence: list[EvidenceChunk] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    output: dict[str, Any] | None = None
    limitations: list[Limitation] = field(default_factory=list)
    errors: list[tuple[ErrorCode, str]] = field(default_factory=list)
    model: ModelReference | None = None
    partial: bool = False
    requires_review: bool = True
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


Operation = Callable[[EngineRequest], Outcome]
logger = logging.getLogger(__name__)


class BaseEngine:
    engine_id: ClassVar[str]
    version: ClassVar[str] = "0.1.0"

    def __init__(self, services: Services) -> None:
        self.services = services

    @property
    def spec(self) -> EngineSpec:
        return next(s for s in load_engines() if s.id == self.engine_id)

    def operations(self) -> dict[str, Operation]:
        raise NotImplementedError

    def validate_input(self, request: EngineRequest) -> None:
        _validate_envelope(self.spec, request)

    def check_readiness(self) -> Readiness:
        return Readiness(ready=True)

    def check_operation(self, operation: str) -> Readiness:
        """Override when readiness differs per operation."""
        return self.check_readiness()

    def execute(self, request: EngineRequest) -> EngineResult:
        started, clock = now(), time.monotonic()
        operation = self.operations().get(request.operation)
        try:
            if operation is None:
                raise unavailable(
                    ErrorCode.NOT_IMPLEMENTED,
                    f"{self.engine_id} {request.operation} is specified but not implemented.",
                )
            if self.services.cancelled():
                raise EngineFailure(ErrorCode.CANCELLED, "The run was cancelled.")
            outcome = operation(request)
        except InputValidationError as exc:
            return self._failed(
                request, EngineFailure(ErrorCode.VALIDATION_FAILED, str(exc)), started
            )
        except EngineFailure as exc:
            return self._failed(request, exc, started)
        except Exception as exc:  # malformed input must end in an explicit failure, not a crash
            logger.error("engine %s failed: %s", self.engine_id, type(exc).__name__)
            failure = EngineFailure(
                ErrorCode.INTERNAL_ERROR, "The engine could not process the input."
            )
            return self._failed(request, failure, started)
        status = EngineRunStatus.PARTIAL if outcome.partial else EngineRunStatus.SUCCEEDED
        return self._result(
            request,
            started,
            status=status,
            execution_mode=ExecutionMode.LIVE,
            findings=outcome.findings,
            evidence=outcome.evidence,
            citations=outcome.citations,
            output=outcome.output,
            limitations=outcome.limitations,
            errors=[error(c, m, self.engine_id) for c, m in outcome.errors],
            model=outcome.model,
            requires_review=outcome.requires_review or bool(outcome.findings),
            usage=CostUsage(
                input_tokens=outcome.input_tokens,
                output_tokens=outcome.output_tokens,
                cost_usd=outcome.cost_usd,
                wall_time_ms=int((time.monotonic() - clock) * 1000),
            ),
        )

    def validate_output(self, result: EngineResult) -> None:
        validate("EngineResult", result.model_dump(mode="json"))

    def _failed(self, request: EngineRequest, exc: EngineFailure, started: Any) -> EngineResult:
        down = exc.status in (EngineRunStatus.UNAVAILABLE, EngineRunStatus.NOT_IMPLEMENTED)
        return self._result(
            request,
            started,
            status=exc.status,
            execution_mode=ExecutionMode.UNAVAILABLE if down else ExecutionMode.LIVE,
            errors=[
                error(
                    exc.code,
                    exc.message,
                    self.engine_id,
                    retryable=exc.retryable,
                    operation=request.operation,
                )
            ],
            requires_review=False,
        )

    def _result(self, request: EngineRequest, started: Any, **fields: Any) -> EngineResult:
        data: dict[str, Any] = {
            "findings": [],
            "evidence": [],
            "citations": [],
            "output": None,
            "limitations": [],
            "model": None,
            "usage": CostUsage(input_tokens=0, output_tokens=0, cost_usd=0, wall_time_ms=0),
        } | fields
        return EngineResult(
            schema_version=CONTRACT_VERSION,
            workspace_id=request.workspace_id,
            case_id=request.case_id,
            correlation_id=request.correlation_id,
            execution_id=request.execution_id,
            created_at=now(),
            provenance=provenance(
                self.engine_id, self.version, artifacts=request.artifact_ids, parents=[request.id]
            ),
            run_id=uuid4(),
            engine_id=self.engine_id,
            engine_version=self.version,
            confidence=None,
            started_at=started,
            completed_at=now(),
            **data,
        )
