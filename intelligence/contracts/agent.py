"""Runtime agent entry point. No agent is implemented; every run is explicitly UNAVAILABLE."""

from datetime import UTC, datetime
from uuid import uuid4

from intelligence.contracts.engine import NO_USAGE, UNIMPLEMENTED_VERSION
from intelligence.registry import load_agents
from vaidya_contracts import CONTRACT_VERSION, validate
from vaidya_contracts.models import (
    AgentRun,
    AgentRunStatus,
    EngineError,
    ErrorCode,
    ExecutionMode,
    Provenance,
    WorkflowRun,
)


class UnknownAgentError(LookupError):
    pass


def run_agent(agent_id: str, workflow: WorkflowRun) -> AgentRun:
    spec = next((a for a in load_agents() if a.id == agent_id), None)
    if spec is None:
        raise UnknownAgentError(f"unknown agent {agent_id!r}")
    now = datetime.now(UTC)
    run = AgentRun(
        schema_version=CONTRACT_VERSION,
        id=uuid4(),
        workspace_id=workflow.workspace_id,
        case_id=workflow.case_id,
        correlation_id=workflow.correlation_id,
        execution_id=workflow.execution_id,
        created_at=now,
        provenance=Provenance(
            produced_by=spec.id,
            producer_version=UNIMPLEMENTED_VERSION,
            source_artifact_ids=[],
            parent_ids=[workflow.id],
            notes=None,
        ),
        workflow_run_id=workflow.id,
        agent_id=spec.id,
        agent_version=UNIMPLEMENTED_VERSION,
        prompt_version=None,
        model=None,
        status=AgentRunStatus.UNAVAILABLE,
        tools_called=[],
        attempts=1,
        usage=NO_USAGE,
        started_at=now,
        completed_at=now,
        execution_mode=ExecutionMode.UNAVAILABLE,
        errors=[
            EngineError(
                code=ErrorCode.NOT_IMPLEMENTED,
                message=f"{spec.name} is specified but not implemented.",
                retryable=False,
                component=spec.id,
                details={},
                occurred_at=now,
            )
        ],
    )
    validate("AgentRun", run.model_dump(mode="json"))
    return run
