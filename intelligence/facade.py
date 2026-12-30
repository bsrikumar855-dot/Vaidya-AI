"""The stable entry point for the platform. Everything else in this package may change.

intel = Intelligence(Services(artifacts=..., evidence=...))
outcome = intel.analyze(analysis_request)        # any AnalysisType except REPORT
outcome = intel.resume(analysis_request, run_id) # after a crash; needs Services.checkpoints
report = intel.report(outcome, title="...")
"""

from typing import Any
from uuid import UUID

from intelligence.agents.report import assemble_report
from intelligence.contracts.engine import build_engine, run_engine
from intelligence.contracts.services import Services
from intelligence.orchestration.graph.runner import WorkflowOutcome, WorkflowRunner
from intelligence.orchestration.workflows.definitions import WORKFLOWS, Context
from intelligence.registry import load_engines
from vaidya_contracts import parse
from vaidya_contracts.models import AnalysisRequest, ClinicalReport, EngineRequest, EngineResult


class Intelligence:
    def __init__(self, services: Services | None = None) -> None:
        self.services = services or Services()
        self._cancelled: set[UUID] = set()

    def run(self, request: EngineRequest) -> EngineResult:
        """One engine operation."""
        return run_engine(request, self.services)

    def analyze(
        self,
        request: AnalysisRequest,
        *,
        inputs: Context | None = None,
        allow_external_providers: bool = False,
        job_id: UUID | None = None,
        data_classification: str | None = None,
    ) -> WorkflowOutcome:
        """Run the workflow for request.analysis_type. Blocking: call it from a worker.

        The request must already be authorized. `inputs` carries stored records a workflow reads
        (observations, claims, evidence) for timeline, multimodal and graph analyses.
        External providers need allow_external_providers and data_classification of
        SYNTHETIC or DEIDENTIFIED.
        """
        parse(AnalysisRequest, request.model_dump(mode="json"))
        if request.analysis_type.value not in WORKFLOWS:
            raise ValueError(f"no workflow for {request.analysis_type.value}; use report()")
        self._check_inputs(request, inputs or {})
        return self._drive(
            request,
            job_id,
            inputs=inputs,
            allow_external_providers=allow_external_providers,
            data_classification=data_classification,
        )

    def resume(
        self,
        request: AnalysisRequest,
        run_id: UUID,
        *,
        allow_external_providers: bool = False,
        job_id: UUID | None = None,
        data_classification: str | None = None,
    ) -> WorkflowOutcome:
        """Continue an interrupted run from its checkpoint. `request` is the original one.

        Raises CheckpointError for an unknown, foreign, altered or finished run.
        """
        parse(AnalysisRequest, request.model_dump(mode="json"))
        return self._drive(
            request,
            job_id,
            resume_run_id=run_id,
            allow_external_providers=allow_external_providers,
            data_classification=data_classification,
        )

    def _drive(
        self, request: AnalysisRequest, job_id: UUID | None, **options: Any
    ) -> WorkflowOutcome:
        key = job_id or request.id
        outer = self.services.cancelled
        ids = {key}  # a resumed run also answers to the job id restored from its checkpoint
        services = Services(
            **{
                **self.services.__dict__,
                "cancelled": lambda: bool(ids & self._cancelled) or outer(),
            }
        )
        try:
            runner = WorkflowRunner(request, services, job_id=job_id, **options)
            ids.add(runner.job_id)
            return runner.run()
        finally:
            self._cancelled -= ids

    def cancel(self, job_id: UUID) -> None:
        """Ask a running job (job_id, or request id) to stop before its next step."""
        self._cancelled.add(job_id)

    def report(self, outcome: WorkflowOutcome, *, title: str) -> ClinicalReport:
        return assemble_report(outcome, title)

    def engine_readiness(self) -> dict[str, dict[str, Any]]:
        """Readiness with the configured services, per operation."""
        report: dict[str, dict[str, Any]] = {}
        for spec in load_engines():
            engine = build_engine(spec.id, self.services)
            check = getattr(engine, "check_operation", None)
            implemented = set(engine.operations()) if hasattr(engine, "operations") else set()
            operations = {}
            for name in spec.operations:
                if name not in implemented:
                    operations[name] = {"ready": False, "reasons": ["not implemented"]}
                    continue
                state = check(name) if check else engine.check_readiness()
                operations[name] = {"ready": state.ready, "reasons": list(state.reasons)}
            report[spec.id] = operations
        return report

    @staticmethod
    def _check_inputs(request: AnalysisRequest, inputs: Context) -> None:
        """Stored records handed to a workflow must belong to the request's workspace and case."""
        for key in ("observations", "claims", "contradictions"):
            for item in inputs.get(key, []):
                if item.get("workspace_id") != str(request.workspace_id) or item.get("case_id") != (
                    str(request.case_id) if request.case_id else None
                ):
                    raise ValueError(
                        f"inputs.{key} contains a record from another workspace or case"
                    )
