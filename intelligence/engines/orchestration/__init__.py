"""E13: start a registered workflow, or resume one from the platform's checkpoint store."""

from uuid import UUID, uuid4

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.build import dump, record
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.orchestration.graph.checkpoint import CheckpointError
from intelligence.orchestration.graph.runner import WorkflowOutcome, WorkflowRunner
from vaidya_contracts import ContractError, parse
from vaidya_contracts.models import AnalysisRequest, EngineRequest, ErrorCode


class OrchestrationEngine(BaseEngine):
    engine_id = "E13"

    def operations(self) -> dict[str, Operation]:
        return {"start": self.start, "resume": self.resume}

    def check_operation(self, operation: str) -> Readiness:
        if operation == "resume" and (
            self.services.checkpoints is None or self.services.checkpoint_key is None
        ):
            return Readiness(ready=False, reasons=("E13 has no checkpoint store and key",))
        return Readiness(ready=True)

    def resume(self, request: EngineRequest) -> Outcome:
        """payload: workflow_run_id, and `request`, the original AnalysisRequest as stored."""
        try:
            run_id = UUID(str(request.payload.get("workflow_run_id")))
            analysis = parse(AnalysisRequest, request.payload.get("request") or {})
        except (ContractError, ValueError, TypeError) as exc:
            raise InputValidationError("payload needs a workflow_run_id and a request") from exc
        if (analysis.workspace_id, analysis.case_id) != (request.workspace_id, request.case_id):
            raise InputValidationError("the request belongs to another workspace or case")
        return self._drive(analysis, request, run_id)

    def _drive(
        self, analysis: AnalysisRequest, request: EngineRequest, run_id: UUID | None
    ) -> Outcome:
        try:
            done: WorkflowOutcome = WorkflowRunner(
                analysis,
                self.services,
                allow_external_providers=request.allow_external_providers,
                resume_run_id=run_id,
            ).run()
        except CheckpointError as exc:
            if exc.code is ErrorCode.DEPENDENCY_UNAVAILABLE:
                raise unavailable(exc.code, exc.message) from exc
            raise EngineFailure(exc.code, exc.message) from exc
        return Outcome(
            output={"workflow_run": dump(done.run), "events": [dump(e) for e in done.events]},
            cost_usd=done.run.usage.cost_usd,
            input_tokens=done.run.usage.input_tokens,
            output_tokens=done.run.usage.output_tokens,
        )

    def start(self, request: EngineRequest) -> Outcome:
        p = request.payload
        try:
            analysis = record(
                AnalysisRequest,
                request,
                self.engine_id,
                self.version,
                id=uuid4(),
                analysis_type=p.get("analysis_type"),
                artifact_ids=list(request.artifact_ids),
                claim_text=p.get("claim_text"),
                question=p.get("question"),
                requested_by=p.get("requested_by"),
                idempotency_key=p.get("idempotency_key"),
                budget=p.get("budget"),
            )
        except (ContractError, ValueError) as exc:
            raise InputValidationError("payload is not a valid analysis request") from exc
        return self._drive(analysis, request, None)
