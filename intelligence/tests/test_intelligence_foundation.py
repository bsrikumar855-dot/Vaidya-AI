import json
from pathlib import Path
from typing import ClassVar
from uuid import uuid4

import pytest
import yaml

from intelligence.contracts import (
    Engine,
    InputValidationError,
    NotImplementedEngine,
    Readiness,
    UnknownEngineError,
    get_engine,
    run_agent,
    run_engine,
)
from intelligence.contracts import engine as engine_module
from intelligence.contracts.agent import UnknownAgentError
from intelligence.contracts.engine import ResultMismatchError
from intelligence.orchestration.state import advance
from intelligence.registry import (
    ModelUnavailableError,
    load_agents,
    load_engines,
    load_manifests,
    require_model,
)
from vaidya_contracts import InvalidTransitionError, parse, validate
from vaidya_contracts.models import (
    AgentRunStatus,
    EngineRequest,
    EngineResult,
    EngineRunStatus,
    ErrorCode,
    ExecutionMode,
    JobState,
    WorkflowRun,
    WorkflowState,
)

ROOT = Path(__file__).parents[2]
EXAMPLES = ROOT / "packages/shared-contracts/examples/valid"
MANIFESTS = ROOT / "model-service/manifests"
ENGINES = load_engines()
AGENTS = load_agents()


def example(name: str) -> dict:
    return json.loads((EXAMPLES / f"{name}.json").read_text())


def request(engine_id: str, operation: str) -> EngineRequest:
    return parse(
        EngineRequest,
        {**example("engine-request"), "engine_id": engine_id, "operation": operation},
    )


def test_registries_are_complete_and_unique() -> None:
    assert [e.id for e in ENGINES] == [f"E{i:02d}" for i in range(1, 25)]
    assert [a.id for a in AGENTS] == [f"A{i:02d}" for i in range(1, 9)]
    assert len({e.directory for e in ENGINES}) == 24
    assert len({a.directory for a in AGENTS}) == 8


def test_requirement_references_exist_and_safety_rules_are_covered() -> None:
    known = set(
        yaml.safe_load((ROOT / "docs/product/requirements.yaml").read_text())["requirements"]
    )
    used = {r for entry in (*ENGINES, *AGENTS) for r in entry.requirements}
    assert used <= known
    safety = next(e for e in ENGINES if e.id == "E22")
    assert set(safety.requirements) == {r for r in known if r.startswith("SAFE-")}


def test_engine_dependencies_have_no_cycle() -> None:
    graph = {e.id: set(e.depends_on.engines) for e in ENGINES}
    while graph:
        ready = {k for k, deps in graph.items() if not deps & graph.keys()}
        assert ready, f"dependency cycle among {sorted(graph)}"
        graph = {k: v for k, v in graph.items() if k not in ready}


@pytest.mark.parametrize("spec", ENGINES, ids=lambda s: s.id)
def test_no_engine_produces_findings_without_services_or_input(spec) -> None:
    """With nothing configured and an empty payload every operation refuses or finds nothing."""
    assert isinstance(get_engine(spec.id), Engine)
    for operation in spec.operations:
        try:
            result = run_engine(request(spec.id, operation))
        except InputValidationError:
            continue
        validate("EngineResult", result.model_dump(mode="json"))
        assert result.findings == [] and result.confidence is None
        if result.execution_mode is ExecutionMode.UNAVAILABLE:
            assert result.errors and result.output is None


def test_unknown_engine_and_bad_requests_are_refused() -> None:
    with pytest.raises(UnknownEngineError):
        get_engine("E25")
    with pytest.raises(InputValidationError):
        run_engine(request("E06", "diagnose"))
    with pytest.raises(InputValidationError):
        get_engine("E06").validate_input(request("E03", "parse_document"))


@pytest.mark.parametrize("agent", AGENTS, ids=lambda a: a.id)
def test_every_agent_run_is_explicitly_unavailable(agent) -> None:
    run = run_agent(agent.id, parse(WorkflowRun, example("workflow-run")))
    assert run.status is AgentRunStatus.UNAVAILABLE and run.tools_called == []
    assert run.errors[0].code is ErrorCode.NOT_IMPLEMENTED


def test_unknown_agent_is_refused() -> None:
    with pytest.raises(UnknownAgentError):
        run_agent("A09", parse(WorkflowRun, example("workflow-run")))


def test_verifier_cannot_reach_generator_context() -> None:
    verifier = next(a for a in AGENTS if a.id == "A06")
    assert "E15" not in verifier.engines
    assert not {"read_observations", "submit_report_draft"} & set(verifier.allowed_tools)


def test_all_manifests_load_and_none_is_available() -> None:
    manifests = load_manifests(MANIFESTS)
    assert manifests
    for model_id in manifests:
        with pytest.raises(ModelUnavailableError):
            require_model(manifests, model_id)


def test_unregistered_model_is_unavailable() -> None:
    with pytest.raises(ModelUnavailableError, match="not registered"):
        require_model({}, "does-not-exist")


def test_engine_model_references_are_registered() -> None:
    manifests = load_manifests(MANIFESTS)
    for spec in ENGINES:
        # Entries with a space are prose for provider-configured LLMs.
        for ref in (m for m in spec.models if " " not in m):
            assert spec.id in {e.root for e in manifests[ref].engine_ids}


def test_workflow_state_advances_only_through_the_shared_machine() -> None:
    state = parse(WorkflowState, example("workflow-state"))
    nxt = advance(state, JobState.VERIFYING)
    assert nxt.checkpoint_seq == state.checkpoint_seq + 1
    with pytest.raises(InvalidTransitionError):
        advance(state, JobState.COMPLETED)


class StubEngine(NotImplementedEngine):
    """Ready engine that returns whatever the test prepared."""

    ready = True
    executed = False
    overrides: ClassVar[dict[str, object]] = {}

    def check_readiness(self) -> Readiness:
        return Readiness(ready=self.ready, reasons=() if self.ready else ("index is missing",))

    def execute(self, request: EngineRequest) -> EngineResult:
        self.executed = True
        return super().execute(request).model_copy(update=self.overrides)


@pytest.mark.parametrize("field", ["workspace_id", "case_id", "correlation_id", "execution_id"])
def test_result_for_another_request_is_rejected(
    monkeypatch: pytest.MonkeyPatch, field: str
) -> None:
    stub = StubEngine(next(e for e in ENGINES if e.id == "E06"))
    stub.overrides = {field: uuid4()}
    monkeypatch.setattr(engine_module, "get_engine", lambda *_: stub)
    with pytest.raises(ResultMismatchError, match=field):
        run_engine(request("E06", "classify_image"))


def test_engine_that_is_not_ready_is_never_executed(monkeypatch: pytest.MonkeyPatch) -> None:
    stub = StubEngine(next(e for e in ENGINES if e.id == "E06"))
    stub.ready = False
    monkeypatch.setattr(engine_module, "get_engine", lambda *_: stub)
    result = run_engine(request("E06", "classify_image"))
    assert not stub.executed
    assert result.status is EngineRunStatus.UNAVAILABLE
    assert result.errors[0].message == "index is missing"
