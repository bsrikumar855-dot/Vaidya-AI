"""The eight runtime agents: permission, budget, timeout and retry enforcement around engines.

Agents here are deterministic coordinators. They hold no prompts of their own and never call a
model directly; language-model work happens inside E15 and E19, which have versioned prompts.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from uuid import uuid4

from intelligence.contracts.build import error, now, record
from intelligence.contracts.engine import InputValidationError, run_engine
from intelligence.contracts.services import Services
from intelligence.registry import load_agents
from intelligence.registry.specs import AgentSpec
from vaidya_contracts.models import (
    AgentRun,
    AgentRunStatus,
    CostUsage,
    EngineRequest,
    EngineResult,
    EngineRunStatus,
    ErrorCode,
    ExecutionMode,
)

VERSION = "0.1.0"


class AgentPermissionError(PermissionError):
    pass


def agent_spec(agent_id: str) -> AgentSpec:
    return next(a for a in load_agents() if a.id == agent_id)


@dataclass
class AgentSession:
    """One agent's execution inside one workflow run."""

    agent_id: str
    services: Services
    steps: int = 0
    cost_usd: float = 0.0
    attempts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    timed_out: bool = False
    over_budget: bool = False
    tools: list[str] = field(default_factory=list)
    results: list[EngineResult] = field(default_factory=list)
    started_at: object = field(default_factory=now)
    clock: float = field(default_factory=time.monotonic)

    def call(self, request: EngineRequest) -> EngineResult | None:
        """Run one engine the agent is permitted to use. None means stopped by budget or timeout."""
        spec = agent_spec(self.agent_id)
        if request.engine_id not in spec.engines:
            raise AgentPermissionError(f"{self.agent_id} may not call {request.engine_id}")
        if self.steps >= spec.budget.max_steps or self.cost_usd > spec.budget.max_cost_usd:
            self.over_budget = True
            return None
        self.steps += 1
        self.tools.append(f"{request.engine_id}.{request.operation}")
        request = request.model_copy(
            update={
                "max_cost_usd": min(request.max_cost_usd, spec.budget.max_cost_usd - self.cost_usd)
            }
        )
        timeout = min(request.timeout_ms / 1000, spec.timeout_s)
        for _ in range(spec.max_retries + 1):
            self.attempts += 1
            pool = ThreadPoolExecutor(max_workers=1)
            try:
                result = pool.submit(run_engine, request, self.services).result(timeout=timeout)
            except FutureTimeout:
                self.timed_out = True
                return None
            finally:
                # A Python thread cannot be killed; a timed-out engine finishes unobserved.
                pool.shutdown(wait=False, cancel_futures=True)
            self.cost_usd += result.usage.cost_usd
            self.input_tokens += result.usage.input_tokens
            self.output_tokens += result.usage.output_tokens
            retry = result.status is EngineRunStatus.FAILED and any(
                e.retryable for e in result.errors
            )
            if not retry:
                break
        self.results.append(result)
        return result

    def finish(self, request: EngineRequest, workflow_run_id: object) -> AgentRun:
        statuses = {r.status for r in self.results}
        succeeded = statuses & {EngineRunStatus.SUCCEEDED, EngineRunStatus.PARTIAL}
        down = {EngineRunStatus.UNAVAILABLE, EngineRunStatus.NOT_IMPLEMENTED}
        if self.over_budget:
            status = AgentRunStatus.BUDGET_EXCEEDED
        elif self.timed_out:
            status = AgentRunStatus.TIMED_OUT
        elif succeeded:
            status = AgentRunStatus.SUCCEEDED
        elif EngineRunStatus.FAILED in statuses:
            status = AgentRunStatus.FAILED
        elif EngineRunStatus.ABSTAINED in statuses:
            status = AgentRunStatus.ABSTAINED
        else:
            status = AgentRunStatus.UNAVAILABLE
        errors = [e for r in self.results for e in r.errors]
        if status is AgentRunStatus.BUDGET_EXCEEDED:
            errors.append(
                error(ErrorCode.BUDGET_EXCEEDED, "Agent budget exhausted.", self.agent_id)
            )
        if status is AgentRunStatus.TIMED_OUT:
            errors.append(error(ErrorCode.TIMEOUT, "Agent step timed out.", self.agent_id))
        mode = (
            ExecutionMode.UNAVAILABLE
            if status is AgentRunStatus.UNAVAILABLE or statuses <= down
            else ExecutionMode.LIVE
        )
        return record(
            AgentRun,
            request,
            self.agent_id,
            VERSION,
            id=uuid4(),
            workflow_run_id=workflow_run_id,
            agent_id=self.agent_id,
            agent_version=VERSION,
            prompt_version=None,
            model=next((r.model for r in self.results if r.model), None),
            status=status,
            tools_called=self.tools,
            attempts=max(self.attempts, 1),
            usage=CostUsage(
                input_tokens=self.input_tokens,
                output_tokens=self.output_tokens,
                cost_usd=self.cost_usd,
                wall_time_ms=int((time.monotonic() - self.clock) * 1000),
            ),
            started_at=self.started_at,
            completed_at=now(),
            execution_mode=mode,
            errors=errors,
        )


__all__ = ["AgentPermissionError", "AgentSession", "InputValidationError", "agent_spec"]
