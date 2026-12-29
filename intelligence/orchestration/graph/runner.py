"""Drives a registered workflow as a LangGraph loop with budgets, checkpoints and the safety gate."""

import time
from dataclasses import dataclass, field
from typing import Any, TypedDict
from uuid import UUID, uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from intelligence.agents.runtime import AgentSession
from intelligence.contracts.build import dump, error, now, record
from intelligence.contracts.engine import NO_USAGE, run_engine
from intelligence.contracts.services import Services
from intelligence.orchestration.workflows.definitions import WORKFLOW_IDS, WORKFLOWS, Context, Step
from vaidya_contracts import assert_transition
from vaidya_contracts.models import (
    AgentRun,
    AnalysisRequest,
    CostUsage,
    EngineError,
    EngineRequest,
    EngineResult,
    EngineRunStatus,
    ErrorCode,
    ExecutionMode,
    JobEvent,
    JobState,
    WorkflowRun,
)

VERSION = "0.1.0"
TERMINAL = {JobState.COMPLETED, JobState.FAILED, JobState.CANCELLED, JobState.ABSTAINED}
RAN = {EngineRunStatus.SUCCEEDED, EngineRunStatus.PARTIAL}


class GraphState(TypedDict):
    cursor: int
    halted: bool


@dataclass
class WorkflowOutcome:
    run: WorkflowRun
    events: list[JobEvent]
    agent_runs: list[AgentRun]
    results: list[EngineResult]
    context: Context
    steps: list[dict[str, Any]] = field(default_factory=list)


class WorkflowRunner:
    """One instance per run. The graph checkpoints after every step under the workflow run id."""

    def __init__(
        self,
        request: AnalysisRequest,
        services: Services,
        *,
        inputs: Context | None = None,
        allow_external_providers: bool = False,
        job_id: UUID | None = None,
        data_classification: str | None = None,
    ) -> None:
        self.request = request
        self.services = services
        self.allow_external = allow_external_providers
        self.data_classification = data_classification
        self.job_id = job_id or uuid4()
        self.run_id = uuid4()
        self.steps = WORKFLOWS[request.analysis_type.value]
        self.state = JobState.QUEUED
        self.events: list[JobEvent] = []
        self.sessions: dict[str, AgentSession] = {}
        self.results: list[EngineResult] = []
        self.step_log: list[dict[str, Any]] = []
        self.errors: list[EngineError] = []
        self.cost = 0.0
        self.tokens = [0, 0]
        self.context: Context = {
            "observations": [],
            "claims": [],
            "verifications": [],
            "contradictions": [],
            "evidence": [],
            "sources": [],
            "claim_text": request.claim_text,
            "question": request.question,
        } | (inputs or {})
        self.clock = time.monotonic()
        self.started_at = now()
        self.max_cost = request.budget.max_cost_usd
        self.max_ms = request.budget.max_wall_time_ms
        self.max_steps = request.budget.max_agent_steps

    # -- envelopes ---------------------------------------------------------------------------

    def engine_request(self, engine: str, operation: str, payload: dict[str, Any]) -> EngineRequest:
        remaining_ms = max(1000, self.max_ms - int((time.monotonic() - self.clock) * 1000))
        return record(
            EngineRequest,
            _Envelope(self.request),
            "workflow",
            VERSION,
            artifacts=list(self.request.artifact_ids),
            parents=[self.request.id],
            engine_id=engine,
            operation=operation,
            artifact_ids=list(self.request.artifact_ids),
            payload=payload
            | (
                {"data_classification": self.data_classification}
                if self.data_classification and engine in ("E07", "E09", "E14", "E15", "E19")
                else {}
            ),
            timeout_ms=remaining_ms,
            max_cost_usd=max(0.0, self.max_cost - self.cost),
            allow_external_providers=self.allow_external,
        )

    def event(
        self,
        event_type: str,
        message: str | None = None,
        component: str | None = None,
        previous: JobState | None = None,
    ) -> None:
        item = record(
            JobEvent,
            _Envelope(self.request),
            "workflow",
            VERSION,
            job_id=self.job_id,
            seq=len(self.events) + 1,
            event_type=event_type,
            state=self.state,
            previous_state=previous,
            component=component,
            message=message,
        )
        self.events.append(item)
        self.services.emit("job_event", dump(item))

    def move(self, target: JobState) -> None:
        assert_transition(self.state, target)
        previous, self.state = self.state, target
        self.event("state_changed", previous=previous)

    def stop(self, state: JobState, code: ErrorCode, message: str) -> None:
        self.errors.append(error(code, message, "A01"))
        self.move(state)

    # -- graph -------------------------------------------------------------------------------

    def _node(self, graph_state: GraphState) -> GraphState:
        cursor = graph_state["cursor"]
        step = self.steps[cursor]
        halted = not self._run_step(step)
        return {"cursor": cursor + 1, "halted": halted}

    def _run_step(self, step: Step) -> bool:
        if self.services.cancelled():
            self.stop(JobState.CANCELLED, ErrorCode.CANCELLED, "The run was cancelled.")
            return False
        items = step.items(self.context)
        if not items:
            self._log(step, "SKIPPED", None, 0)
            return True
        if step.verifying and self.state is JobState.PROCESSING:
            self.move(JobState.VERIFYING)
        produced = False
        for item in items:
            used = sum(s.steps for s in self.sessions.values())
            if (
                used >= self.max_steps
                or self.cost > self.max_cost
                or (time.monotonic() - self.clock) * 1000 >= self.max_ms
            ):
                self.context["budget_exceeded"] = True
                self.stop(JobState.ABSTAINED, ErrorCode.BUDGET_EXCEEDED, "Run budget exhausted.")
                return False
            session = self.sessions.setdefault(step.agent, AgentSession(step.agent, self.services))
            self.event("step_started", step.operation, step.engine)
            request = self.engine_request(
                step.engine, step.operation, step.payload(self.context, item)
            )
            before = session.cost_usd
            result = session.call(request)
            self.cost += session.cost_usd - before
            if result is None:
                code = ErrorCode.TIMEOUT if session.timed_out else ErrorCode.BUDGET_EXCEEDED
                self.event("step_failed", code.value, step.engine)
                self._log(step, "FAILED", None, session.attempts)
                self.stop(JobState.ABSTAINED, code, "A step stopped before completing.")
                return False
            self.results.append(result)
            self.tokens[0] += result.usage.input_tokens
            self.tokens[1] += result.usage.output_tokens
            ran = result.status in RAN
            produced |= ran
            self._collect(result)
            self.event("step_completed" if ran else "step_failed", result.status.value, step.engine)
            status = (
                "SUCCEEDED"
                if ran
                else "UNAVAILABLE"
                if result.status is EngineRunStatus.NOT_IMPLEMENTED
                else result.status.value
            )
            self._log(step, status, result.run_id, 1)
        if self.services.cancelled():
            self.stop(JobState.CANCELLED, ErrorCode.CANCELLED, "The run was cancelled.")
            return False
        if step.essential and not produced:
            last = self.results[-1]
            abstained = last.status in (
                EngineRunStatus.ABSTAINED,
                EngineRunStatus.UNAVAILABLE,
                EngineRunStatus.NOT_IMPLEMENTED,
            )
            self.errors.extend(last.errors)
            self.move(JobState.ABSTAINED if abstained else JobState.FAILED)
            return False
        return True

    def _log(self, step: Step, status: str, run_id: UUID | None, attempts: int) -> None:
        self.step_log.append(
            {
                "step_id": step.step_id,
                "component": step.engine,
                "status": status,
                "run_id": run_id,
                "attempts": attempts,
            }
        )

    def _collect(self, result: EngineResult) -> None:
        ctx, out = self.context, result.output or {}
        if result.findings:
            found = [dump(f) for f in result.findings]
            if result.engine_id == "E05":
                replaced = {str(p) for f in result.findings for p in f.provenance.parent_ids}
                ctx["observations"] = [o for o in ctx["observations"] if o["id"] not in replaced]
            ctx["observations"] = ctx["observations"] + found
        if result.evidence:
            known = {e["id"] for e in ctx["evidence"]}
            ctx["evidence"] += [dump(e) for e in result.evidence if str(e.id) not in known]
            ctx["chunk_ids"] = [e["id"] for e in ctx["evidence"]]
        ctx["sources"] += out.get("sources", [])
        if "pages" in out and result.engine_id == "E03":
            artifact = str(self.request.artifact_ids[0])
            ctx["pages"] = [
                {"artifact_id": artifact, "page": p["page"], "text": p["text"]}
                for p in out["pages"]
                if p["text"]
            ]
        if "generator_model" in out:
            ctx["generator"] = {
                "generator_run_id": str(out.get("generator_run_id") or result.run_id),
                "generator_model": out["generator_model"],
            }
        if "claims" in out:
            ctx["claims"] += out["claims"]
        if "verification" in out:
            ctx["verifications"].append(out["verification"])
            updated = out["claim"]
            ctx["claims"] = [updated if c["id"] == updated["id"] else c for c in ctx["claims"]]
        ctx["contradictions"] += out.get("contradictions", [])
        ctx.setdefault("outputs", {})[f"{result.engine_id}.{result.provenance.parent_ids[0]}"] = out

    def _gate(self) -> None:
        """Every run that produced subjects passes E22. A gate failure fails the job."""
        ctx = self.context
        if self.services.cancelled():
            self.stop(JobState.CANCELLED, ErrorCode.CANCELLED, "The run was cancelled.")
            return
        over = self.cost > self.max_cost or (time.monotonic() - self.clock) * 1000 >= self.max_ms
        if self.state is JobState.PROCESSING:
            self.move(JobState.VERIFYING)
        if over:
            self.stop(JobState.ABSTAINED, ErrorCode.BUDGET_EXCEEDED, "Run budget exhausted.")
            ctx["budget_exceeded"] = True
            return
        subjects = ctx["claims"] or ctx["observations"]
        if not subjects:
            if ctx["evidence"] or self.request.analysis_type.value in (
                "RESEARCH",
                "EVIDENCE_GRAPH",
            ):
                self.move(JobState.AWAITING_REVIEW)
            else:
                self.stop(
                    JobState.ABSTAINED, ErrorCode.EVIDENCE_NOT_FOUND, "Nothing to conclude from."
                )
            return
        payload = {k: ctx[k] for k in ("claims", "observations", "verifications", "contradictions")}
        result = run_engine(
            self.engine_request(
                "E22", "evaluate", payload | {"budget_exceeded": False, "input_rejected": False}
            ),
            self.services,
        )
        self.results.append(result)
        if result.status not in RAN or result.output is None:
            self.stop(JobState.FAILED, ErrorCode.SAFETY_BLOCKED, "The safety gate did not run.")
            return
        ctx["decisions"] = result.output["decisions"]
        target = JobState(result.output["job_state"])
        if target is JobState.FAILED:
            self.stop(target, ErrorCode.SAFETY_BLOCKED, "Every subject was blocked.")
        else:
            self.move(target)

    def run(self) -> WorkflowOutcome:
        self.move(JobState.VALIDATING)
        self.move(JobState.PROCESSING)
        graph = StateGraph(GraphState)
        graph.add_node("step", self._node)  # type: ignore[call-overload]
        graph.add_edge(START, "step")
        graph.add_conditional_edges(
            "step", lambda s: END if s["halted"] or s["cursor"] >= len(self.steps) else "step"
        )
        app = graph.compile(checkpointer=InMemorySaver())
        app.invoke(
            {"cursor": 0, "halted": False},
            {
                "configurable": {"thread_id": str(self.run_id)},
                "recursion_limit": len(self.steps) * 2 + 5,
            },
        )
        if self.state not in TERMINAL:
            self._gate()
        return self.outcome()

    def outcome(self) -> WorkflowOutcome:
        ran = any(r.status in RAN for r in self.results)
        run = record(
            WorkflowRun,
            _Envelope(self.request),
            "workflow",
            VERSION,
            id=self.run_id,
            workflow_id=WORKFLOW_IDS[self.request.analysis_type.value],
            workflow_version=VERSION,
            job_id=self.job_id,
            state=self.state,
            usage=CostUsage(
                input_tokens=self.tokens[0],
                output_tokens=self.tokens[1],
                cost_usd=self.cost,
                wall_time_ms=int((time.monotonic() - self.clock) * 1000),
            )
            if self.results
            else NO_USAGE,
            started_at=self.started_at,
            completed_at=now() if self.state in TERMINAL else None,
            execution_mode=ExecutionMode.LIVE if ran else ExecutionMode.UNAVAILABLE,
            errors=self.errors,
        )
        anchor = self.engine_request("E13", "start", {})
        agents = [s.finish(anchor, self.run_id) for s in self.sessions.values()]
        return WorkflowOutcome(run, self.events, agents, self.results, self.context, self.step_log)


class _Envelope:
    """Adapts an AnalysisRequest to the ownership fields `record` reads."""

    def __init__(self, request: AnalysisRequest) -> None:
        self.id = request.id
        self.workspace_id = request.workspace_id
        self.case_id = request.case_id
        self.correlation_id = request.correlation_id
        self.execution_id = getattr(request, "execution_id", None)
        self.artifact_ids = list(request.artifact_ids)
