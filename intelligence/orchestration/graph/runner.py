"""Drives a registered workflow as a LangGraph loop with budgets, checkpoints and the safety gate.

With Services.checkpoints set, state is saved around every engine call, so another process can
resume an interrupted run. A completed call is not repeated; one in flight at a crash is.
The safety gate is never checkpointed as done: it runs in whichever process finishes the run.
"""

import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, TypedDict
from uuid import UUID, uuid4

from langgraph.graph import END, START, StateGraph

from intelligence.agents.runtime import AgentSession
from intelligence.contracts.build import dump, error, now, record
from intelligence.contracts.engine import NO_USAGE, run_engine
from intelligence.contracts.services import Services
from intelligence.orchestration.graph import checkpoint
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
    WorkflowState,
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
    """One instance per run. Pass resume_run_id to continue an interrupted run."""

    def __init__(
        self,
        request: AnalysisRequest,
        services: Services,
        *,
        inputs: Context | None = None,
        allow_external_providers: bool = False,
        job_id: UUID | None = None,
        data_classification: str | None = None,
        resume_run_id: UUID | None = None,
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
        self.reserved = 0.0  # budget held back for calls a dead worker never reported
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
        self.context.pop("decisions", None)  # only the safety gate may decide
        self.clock = time.monotonic()
        self.started_at = now()
        self.max_cost = request.budget.max_cost_usd
        self.max_ms = request.budget.max_wall_time_ms
        self.max_steps = request.budget.max_agent_steps
        self.cursor = 0
        self.item = 0  # calls already completed within the current step
        self.produced = False
        self.inflight: str | None = None  # agent whose call has not returned
        self.seq = 0
        self.lost = 0  # calls a dead worker started and never finished
        if services.checkpoints is not None:
            checkpoint.require_key(services)  # fail before spending anything
        self.resuming = resume_run_id is not None
        if resume_run_id is not None:
            saved = checkpoint.open_checkpoint(services, request, resume_run_id, len(self.steps))
            if job_id is not None and str(job_id) != saved["job_id"]:
                raise checkpoint.CheckpointError(
                    ErrorCode.VALIDATION_FAILED, "The checkpoint was made for another job."
                )
            self._restore(resume_run_id, saved)

    # -- checkpoints -------------------------------------------------------------------------

    def _save(self) -> None:
        store = self.services.checkpoints
        if store is None:
            return
        self.seq += 1
        elapsed = int((time.monotonic() - self.clock) * 1000)
        body = {
            "format": checkpoint.FORMAT,
            "workspace_id": str(self.request.workspace_id),
            "case_id": str(self.request.case_id) if self.request.case_id else None,
            "run_id": str(self.run_id),
            "job_id": str(self.job_id),
            "request_sha256": checkpoint.request_digest(self.request),
            "state": self.state.value,
            "workflow_state": dump(self._workflow_state(elapsed)),
            "cursor": self.cursor,
            "item": self.item,
            "produced": self.produced,
            "inflight": self.inflight,
            "seq": self.seq,
            "lost": self.lost,
            "reserved": self.reserved,
            "elapsed_ms": elapsed,
            "started_at": self.started_at.isoformat(),
            "cost_usd": self.cost,
            "tokens": self.tokens,
            "context": self.context,
            "events": [dump(e) for e in self.events],
            "results": [dump(r) for r in self.results],
            "errors": [dump(e) for e in self.errors],
            "step_log": [
                s | {"run_id": str(s["run_id"]) if s["run_id"] else None} for s in self.step_log
            ],
            "sessions": {
                agent: {
                    "steps": s.steps,
                    "cost_usd": s.cost_usd,
                    "attempts": s.attempts,
                    "input_tokens": s.input_tokens,
                    "output_tokens": s.output_tokens,
                    "timed_out": s.timed_out,
                    "over_budget": s.over_budget,
                    "tools": s.tools,
                    "results": [str(r.run_id) for r in s.results],
                }
                for agent, s in self.sessions.items()
            },
        }
        sealed = checkpoint.seal(body, checkpoint.require_key(self.services))
        store.save(self.request.workspace_id, self.run_id, sealed)

    def _restore(self, run_id: UUID, saved: dict[str, Any]) -> None:
        self.run_id, self.job_id = run_id, UUID(saved["job_id"])
        self.state = JobState(saved["state"])
        self.cursor, self.item = saved["cursor"], saved["item"]
        self.produced, self.seq = saved["produced"], saved["seq"]
        # Budgets carry over: time, money and calls already used stay used.
        self.clock = time.monotonic() - saved["elapsed_ms"] / 1000
        self.started_at = datetime.fromisoformat(saved["started_at"])
        self.cost, self.tokens = saved["cost_usd"], list(saved["tokens"])
        self.context = saved["context"]
        self.context.pop("decisions", None)  # only the safety gate of this process may decide
        self.events = [JobEvent.model_validate(e) for e in saved["events"]]
        self.results = [EngineResult.model_validate(r) for r in saved["results"]]
        self.errors = [EngineError.model_validate(e) for e in saved["errors"]]
        self.step_log = [
            s | {"run_id": UUID(s["run_id"]) if s["run_id"] else None} for s in saved["step_log"]
        ]
        by_id = {str(r.run_id): r for r in self.results}
        for agent, data in saved["sessions"].items():
            found = [by_id[i] for i in data.pop("results")]
            self.sessions[agent] = AgentSession(agent, self.services, results=found, **data)
        # A lost call counts against the run's step budget, so a crash loop is bounded. It does
        # not count against the agent's own cap, which is sized for one uninterrupted pass.
        self.lost = saved["lost"] + bool(saved["inflight"])
        self.reserved = saved.get("reserved", 0.0)
        if saved["inflight"]:
            # What the dead call spent is unknown: charge one step's share of the budget.
            self.reserved += self.max_cost / max(1, self.max_steps)

    def _workflow_state(self, elapsed_ms: int) -> WorkflowState:
        """The contract view of the checkpoint: references only."""
        used = self.lost + sum(s.steps for s in self.sessions.values())
        return record(
            WorkflowState,
            _Envelope(self.request),
            "workflow",
            VERSION,
            workflow_run_id=self.run_id,
            state=self.state,
            steps=self.step_log,
            checkpoint_seq=self.seq,
            budget_remaining={
                "cost_usd": max(0.0, self.max_cost - self.cost - self.reserved),
                "wall_time_ms": max(0, self.max_ms - elapsed_ms),
                "agent_steps": max(0, self.max_steps - used),
            },
            observation_ids=[o["id"] for o in self.context["observations"]],
            claim_ids=[c["id"] for c in self.context["claims"]],
            contradiction_ids=[c["id"] for c in self.context["contradictions"]],
            safety_decision_id=None,
            errors=self.errors,
            execution_mode=ExecutionMode.LIVE
            if any(r.status in RAN for r in self.results)
            else ExecutionMode.UNAVAILABLE,
        )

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
            max_cost_usd=max(0.0, self.max_cost - self.cost - self.reserved),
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
        halted = not self._run_step(self.steps[cursor])
        self.cursor, self.item, self.produced = cursor + 1, 0, False
        self._save()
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
        for item in items[self.item :]:
            used = self.lost + sum(s.steps for s in self.sessions.values())
            if (
                used >= self.max_steps
                or self.cost + self.reserved > self.max_cost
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
            self.inflight = step.agent
            self._save()
            result = session.call(request)
            self.inflight = None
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
            self.produced |= ran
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
            self.item += 1
            self._save()
        if self.services.cancelled():
            self.stop(JobState.CANCELLED, ErrorCode.CANCELLED, "The run was cancelled.")
            return False
        if step.essential and not self.produced:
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

    def _recheck_sources(self) -> None:
        """Sources retracted since they were read (a resumed run) no longer support anything."""
        store, ctx = self.services.evidence, self.context
        if store is None:
            return

        def records(value: Any) -> Iterator[dict[str, Any]]:
            if isinstance(value, dict):
                yield value
                for child in value.values():
                    yield from records(child)
            elif isinstance(value, list):
                for child in value:
                    yield from records(child)

        def retracted(source_id: Any) -> bool:
            source = store.source(UUID(str(source_id)))
            return source is not None and source.retracted is True

        cited = [r for r in records(ctx) if "evidence_chunk_id" in r and "integrity_status" in r]
        stale = {e["id"] for e in ctx["evidence"] if retracted(e["evidence_source_id"])}
        for citation in cited:
            chunk = store.chunk(UUID(str(citation["evidence_chunk_id"])))
            if chunk is not None and retracted(chunk.evidence_source_id):
                stale.add(str(chunk.id))
        if not stale:
            return
        for citation in cited:
            if str(citation["evidence_chunk_id"]) in stale:
                citation["integrity_status"] = "INVALID"
        ctx["evidence"] = [e for e in ctx["evidence"] if e["id"] not in stale]
        ctx["chunk_ids"] = [e["id"] for e in ctx["evidence"]]

    def _gate(self) -> None:
        """Every run that produced subjects passes E22. A gate failure fails the job."""
        ctx = self.context
        if self.services.cancelled():
            self.stop(JobState.CANCELLED, ErrorCode.CANCELLED, "The run was cancelled.")
            return
        over = (
            self.cost + self.reserved > self.max_cost
            or (time.monotonic() - self.clock) * 1000 >= self.max_ms
        )
        if self.state is JobState.PROCESSING:
            self.move(JobState.VERIFYING)
        if over:
            self.stop(JobState.ABSTAINED, ErrorCode.BUDGET_EXCEEDED, "Run budget exhausted.")
            ctx["budget_exceeded"] = True
            return
        self._recheck_sources()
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
        if not self.resuming:
            self.move(JobState.VALIDATING)
            self.move(JobState.PROCESSING)
            self._save()
        graph = StateGraph(GraphState)
        graph.add_node("step", self._node)  # type: ignore[call-overload]
        graph.add_edge(START, "step")
        graph.add_conditional_edges(
            "step", lambda s: END if s["halted"] or s["cursor"] >= len(self.steps) else "step"
        )
        if self.cursor < len(self.steps):
            graph.compile().invoke(
                {"cursor": self.cursor, "halted": False},
                {"recursion_limit": len(self.steps) * 2 + 5},
            )
        if self.state not in TERMINAL:
            self._gate()
            self._save()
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
