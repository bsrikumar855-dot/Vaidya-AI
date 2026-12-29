"""E13: start a registered workflow. Durable resume needs the platform's checkpoint store."""

from uuid import uuid4

from intelligence.contracts.base import BaseEngine, Operation, Outcome
from intelligence.contracts.build import dump, record
from intelligence.contracts.engine import InputValidationError
from intelligence.orchestration.graph.runner import WorkflowRunner
from vaidya_contracts import ContractError
from vaidya_contracts.models import AnalysisRequest, EngineRequest


class OrchestrationEngine(BaseEngine):
    engine_id = "E13"

    def operations(self) -> dict[str, Operation]:
        return {"start": self.start}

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
        done = WorkflowRunner(
            analysis, self.services, allow_external_providers=request.allow_external_providers
        ).run()
        return Outcome(
            output={"workflow_run": dump(done.run), "events": [dump(e) for e in done.events]},
            cost_usd=done.run.usage.cost_usd,
            input_tokens=done.run.usage.input_tokens,
            output_tokens=done.run.usage.output_tokens,
        )
