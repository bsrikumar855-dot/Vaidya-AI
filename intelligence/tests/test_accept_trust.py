"""Acceptance tests for backlog criteria that no other test pinned down. Synthetic data only."""

import importlib
import logging
import sys
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
import yaml

from intelligence.agents.runtime import AgentPermissionError, AgentSession
from intelligence.contracts.build import dump
from intelligence.contracts.engine import InputValidationError, run_engine
from intelligence.contracts.services import Services
from intelligence.engines.model_routing.engine import MANIFEST_DIR, ModelRoutingEngine
from intelligence.facade import Intelligence
from intelligence.orchestration.workflows.definitions import WORKFLOWS
from intelligence.providers.storage.memory import MemoryArtifactStore
from intelligence.tests.test_trust_engines import (
    CASE,
    CLAIM_TEXT,
    GENERATOR,
    PASSAGE,
    WORKSPACE,
    FakeLLM,
    citation,
    claim,
    codes,
    evidence,
    observation,
    quantity,
    request,
    run,
)
from intelligence.tests.test_workflows import CASE as FLOW_CASE
from intelligence.tests.test_workflows import (
    CLAIM,
    Scripted,
    analysis,
    artifact_for,
    evidence_store,
    generator,
    run_claim,
    verifier,
)
from intelligence.tests.test_workflows import WORKSPACE as FLOW_WORKSPACE
from vaidya_contracts.models import Artifact, JobState


def owned(record: dict[str, Any]) -> dict[str, Any]:
    """Move a trust-engine test record into the workflow tests' workspace and case."""
    return record | {"workspace_id": str(FLOW_WORKSPACE), "case_id": str(FLOW_CASE)}


def services(**over: Any) -> Services:
    fields: dict[str, Any] = {
        "evidence": evidence_store(),
        "generator": generator(),
        "verifier": verifier("SUPPORTS"),
    }
    return Services(**(fields | over))


# --- ENGINE-024 --------------------------------------------------------------


def test_one_correlation_id_links_workflow_agent_engine_and_model_runs() -> None:
    done = run_claim(services())
    cid = str(done.run.correlation_id)
    engines = [dump(r) for r in done.results]
    agents = [dump(a) for a in done.agent_runs]
    assert engines and agents
    assert {str(x.correlation_id) for x in [*done.results, *done.agent_runs, *done.events]} == {cid}
    model = {
        "id": str(uuid4()),
        "engine_run_id": engines[0]["run_id"],
        "correlation_id": cid,
        "workspace_id": str(FLOW_WORKSPACE),
        "status": "SUCCEEDED",
        "model": {"model_id": "m", "provider": "local"},
    }
    # record_run is called in the workflow's workspace and case.
    sent = request("E24", "record_run", runs=[dump(done.run), *agents, *engines, model])
    sent = sent.model_copy(update={"workspace_id": FLOW_WORKSPACE, "case_id": FLOW_CASE})
    spans = run_engine(sent).output["spans"]
    assert {s["correlation_id"] for s in spans} == {cid}
    by_level = {s["level"]: s for s in spans}
    assert set(by_level) == {"workflow", "agent", "engine", "model"}
    assert by_level["workflow"]["id"] == str(done.run.id)
    assert by_level["workflow"]["workflow_version"]
    assert by_level["agent"]["workflow_run_id"] == str(done.run.id)
    assert by_level["agent"]["agent_id"] and by_level["agent"]["agent_version"]
    assert by_level["model"]["engine_run_id"] in {
        s["run_id"] for s in spans if s["level"] == "engine"
    }
    assert by_level["model"]["model_id"] == "m"


def test_usage_totals_do_not_add_the_same_spend_once_per_level() -> None:
    common = {"workspace_id": str(WORKSPACE), "usage": {"input_tokens": 5}}
    runs = [common | {"engine_id": "E19"}, common | {"agent_id": "A06"}]
    assert run("E24", "record_run", runs=runs).output["totals"]["input_tokens"] == 5


def test_logs_and_spans_hold_no_clinical_text(caplog: pytest.LogCaptureFixture) -> None:
    emitted: list[tuple[str, dict[str, Any]]] = []
    caplog.set_level(logging.DEBUG)

    def broken(_: str) -> Any:
        raise RuntimeError(f"cannot process {CLAIM} {PASSAGE}")

    for checker in (verifier("SUPPORTS"), Scripted("scripted-crash", broken)):
        done = run_claim(services(verifier=checker, emit=lambda e, d: emitted.append((e, d))))
    hostile = dump(done.results[0]) | {
        "workspace_id": str(WORKSPACE),
        "output": {"text": CLAIM},
        "errors": [{"code": "INTERNAL_ERROR", "message": CLAIM}],
    }
    traced = run_engine(
        request("E24", "record_run", runs=[hostile]),
        Services(emit=lambda e, d: emitted.append((e, d))),
    )
    assert {e for e, _ in emitted} == {"job_event", "engine_run"}
    assert "E19" in caplog.text  # the crash was logged
    for text in (str(emitted), caplog.text, str(traced.output)):
        assert "Zorvane" not in text


# --- ENGINE-014 --------------------------------------------------------------


def test_passing_over_an_unavailable_model_is_logged(tmp_path: Path) -> None:
    base = yaml.safe_load((MANIFEST_DIR / "nli-entailment.yaml").read_text("utf-8"))
    task, modality = base["tasks"][0], base["modalities"][0]
    ready = {
        "availability": "AVAILABLE",
        "version": "1",
        "checkpoint_source": "synthetic",
        "checksum_sha256": "a" * 64,
        "license": {"code": "t", "weights": "t", "training_data": "t", "verified": True},
        "pending_validation": [],
    }
    for name, extra in (("a-missing", {"availability": "UNAVAILABLE"}), ("b-ready", ready)):
        (tmp_path / f"{name}.yaml").write_text(yaml.safe_dump(base | {"model_id": name} | extra))
    emitted: list[tuple[str, dict[str, Any]]] = []
    engine = ModelRoutingEngine(Services(emit=lambda e, d: emitted.append((e, d))), tmp_path)
    result = engine.execute(request("E14", "select_model", task=task, modality=modality))
    assert result.output["model"]["model_id"] == "b-ready"
    assert result.output["decision"]["skipped_models"] == ["a-missing"]
    [(event, data)] = emitted
    assert (event, data["selected"], data["skipped"]) == (
        "model_fallback",
        "b-ready",
        ["a-missing"],
    )


def test_a_missing_verifier_is_not_replaced_by_the_generator() -> None:
    llm = FakeLLM()
    result = run(
        "E14",
        "select_model",
        Services(generator=llm),
        task="verification",
        modality="CLINICAL_TEXT",
    )
    assert codes(result) == ["MODEL_UNAVAILABLE"] and result.model is None and not llm.calls


@pytest.mark.parametrize("engine", ["E14", "E15", "E19"])
def test_an_unclassified_artifact_outweighs_a_synthetic_label(engine: str) -> None:
    store = MemoryArtifactStore()
    content = b"Synthetic note"
    artifact_id = artifact_for(content, store, "text/plain", "note.txt")
    artifact, _ = store.get(FLOW_WORKSPACE, artifact_id)
    store.add(
        Artifact.model_validate(dump(artifact) | {"data_classification": "UNCLASSIFIED"}), content
    )
    llm = FakeLLM(external=True)
    operation, payload = {
        "E14": ("select_model", {"task": "generation", "modality": "CLINICAL_TEXT"}),
        "E15": ("decompose_claim", {"text": CLAIM_TEXT}),
        "E19": ("verify_claim", {"claim": owned(claim())}),
    }[engine]
    sent = request(engine, operation, external=True, data_classification="SYNTHETIC", **payload)
    sent = sent.model_copy(
        update={
            "workspace_id": FLOW_WORKSPACE,
            "case_id": FLOW_CASE,
            "artifact_ids": [artifact_id],
        }
    )
    result = run_engine(
        sent,
        Services(artifacts=store, evidence=evidence(PASSAGE), generator=llm, verifier=llm),
    )
    assert "FORBIDDEN" in codes(result) and llm.calls == []


# --- ENGINE-011 --------------------------------------------------------------


def test_every_edge_has_provenance_and_input_order_does_not_matter() -> None:
    store = evidence(PASSAGE)
    [chunk], [source] = store.chunks(), store.sources()
    a, b = observation(), observation(assertion="ABSENT", model_run_id=str(uuid4()))
    cited = dump(citation(chunk, PASSAGE, "SUPPORTS", "VALID"))
    subject = claim(citations=[cited], observation_ids=[a["id"]])
    conflicts = run("E18", "detect_clinical", observations=[a, b]).output["contradictions"]
    payload = {
        "observations": [a, b],
        "claims": [subject],
        "evidence": [dump(chunk)],
        "sources": [dump(source)],
        "contradictions": conflicts,
    }
    graph = run("E11", "build_graph", **payload).output
    reordered = payload | {"observations": [b, a]}
    assert run("E11", "build_graph", **reordered).output == graph
    records = {r["id"]: r for group in payload.values() for r in group} | {cited["id"]: cited}
    assert {e["type"] for e in graph["edges"]} == {
        "PART_OF",
        "DERIVED_FROM",
        "PRODUCED_BY",
        "BASED_ON",
        "SUPPORTED_BY",
        "QUOTES",
        "INVOLVES",
    }
    for edge in graph["edges"]:
        assert edge["provenance"]
        for origin in edge["provenance"]:
            made = records[origin["record_id"]]["provenance"]
            assert origin["produced_by"] == made["produced_by"]
            assert origin["producer_version"] == made["producer_version"]


# --- ENGINE-016 and ENGINE-018 / AGENT-007 -----------------------------------


def cross_modal() -> list[dict[str, Any]]:
    """One finding written two ways, as a report and a model label would."""
    return [
        owned(observation("Pleural effusion", category="CONDITION", assertion="ABSENT")),
        owned(observation("Pleural_effusion", category="IMAGING")),
    ]


def test_fusion_links_list_every_source_and_hold_no_merged_value() -> None:
    pair = [observation(quantity=quantity(5)), observation(quantity=quantity(9))]
    [link] = run("E16", "link_observations", observations=pair).output["links"]
    assert link["observation_ids"] == [o["id"] for o in pair]
    assert link["artifact_ids"] == sorted(o["source_spans"][0]["artifact_id"] for o in pair)
    assert link["status"] == "DISAGREE" and "value" not in link and "quantity" not in link


def test_a_fusion_conflict_reaches_the_contradiction_list_and_the_gate() -> None:
    pair = cross_modal()
    done = Intelligence().analyze(
        analysis("MULTIMODAL", artifact_ids=[uuid4()]), inputs={"observations": pair}
    )
    [found] = done.context["contradictions"]
    assert set(found["member_ids"]) == {o["id"] for o in pair}
    assert found["resolution"] == "UNRESOLVED"
    assert all("SAFE-06" in d["triggered_rules"] for d in done.context["decisions"])
    assert [
        str(i) for i in Intelligence().report(done, title="t").unresolved_contradiction_ids
    ] == [found["id"]]


def test_every_pairwise_conflict_is_kept_and_none_can_be_resolved() -> None:
    three = [observation(quantity=quantity(v)) for v in (5, 9, 12)]
    found = run("E18", "detect_clinical", observations=three).output["contradictions"]
    ids = [o["id"] for o in three]
    assert sorted(sorted(c["member_ids"]) for c in found) == sorted(
        sorted([ids[i], ids[j]]) for i, j in ((0, 1), (0, 2), (1, 2))
    )
    assert {c["resolution"] for c in found} == {"UNRESOLVED"}
    with pytest.raises(InputValidationError):
        run("E18", "resolve_contradiction")


def test_a_literature_conflict_keeps_every_cited_passage() -> None:
    store = evidence(PASSAGE, "A second fictional passage.", "A third fictional passage.")
    first, second, third = store.chunks()
    result = run(
        "E18",
        "detect_literature",
        claim=claim(),
        supporting=[dump(citation(c, c.text, "SUPPORTS", "VALID")) for c in (first, second)],
        contradicting=[dump(citation(third, third.text, "CONTRADICTS", "VALID"))],
    )
    [found] = result.output["contradictions"]
    assert set(found["member_ids"]) == {str(c.id) for c in (first, second, third)}


# --- AGENT-005 and AGENT-006 -------------------------------------------------


class Overreaching(Scripted):
    """A generator that also tries to set statuses and to pass its reasoning on."""

    def __init__(self) -> None:
        extra = {
            "claims": [CLAIM],
            "verification_status": "SUPPORTED",
            "review_status": "APPROVED",
            "requires_review": False,
            "rationale": "GENERATOR-RATIONALE",
        }
        super().__init__("scripted-overreach", lambda _: extra)


def test_reasoning_output_cannot_set_verification_or_review_status() -> None:
    store = evidence(PASSAGE)
    chunk_id = str(store.chunks()[0].id)
    forged = {
        "verification_status": "SUPPORTED",
        "verification_result_id": str(uuid4()),
        "review_status": "APPROVED",
        "requires_review": False,
    }
    item = {
        "text": CLAIM_TEXT,
        "observation_ids": [],
        "citations": [{"chunk_id": chunk_id, "quote": PASSAGE}],
    } | forged
    llm = FakeLLM({"claims": [item], "missing_information": []} | forged)
    generated = run(
        "E15",
        "generate_candidates",
        Services(generator=llm, evidence=store),
        question="q?",
        chunk_ids=[chunk_id],
    )
    split = run("E15", "decompose_claim", Services(generator=Overreaching()), text=CLAIM)
    for result in (generated, split):
        [made] = result.output["claims"]
        assert made["verification_status"] == "UNVERIFIED"
        assert made["verification_result_id"] is None
        assert made["requires_review"] is True and "review_status" not in made


@pytest.mark.parametrize("engine", ["E19", "E22"])
def test_the_reasoning_agent_cannot_reach_verification_or_the_gate(engine: str) -> None:
    with pytest.raises(AgentPermissionError):
        AgentSession("A05", Services()).call(request(engine, "evaluate"))


def test_the_verifier_never_receives_the_generator_rationale() -> None:
    checker = verifier("SUPPORTS")
    done = run_claim(services(generator=Overreaching(), verifier=checker))
    assert checker.seen and "GENERATOR-RATIONALE" not in "".join(checker.seen)
    assert "GENERATOR-RATIONALE" not in str(done.context["claims"])
    [check] = done.context["verifications"]
    assert check["verifier_run_id"] and check["generator_run_id"]
    assert check["verifier_run_id"] != check["generator_run_id"]


def test_a_generated_claim_reaches_the_verifier_without_its_reasoning() -> None:
    llm = FakeLLM({"labels": []})
    subject = claim(origin="GENERATED")
    subject["provenance"]["notes"] = "GENERATOR-RATIONALE"
    run(
        "E19",
        "verify_claim",
        Services(evidence=evidence(PASSAGE), verifier=llm),
        claim=subject,
        generator_model=dump(GENERATOR),
    )
    assert llm.calls and "GENERATOR-RATIONALE" not in "".join(llm.calls[0])


# --- AGENT-001 ---------------------------------------------------------------


def test_no_plan_omits_verification_or_hands_the_gate_to_an_agent() -> None:
    for name, steps in WORKFLOWS.items():
        engines = [s.engine for s in steps]
        assert "E22" not in engines, f"{name}: the runner owns the gate"
        if "E15" in engines:  # claim-producing plans
            verify = steps[engines.index("E19")]
            assert engines.index("E19") > engines.index("E15")
            assert verify.verifying and verify.essential


@pytest.mark.parametrize("checker", [verifier("SUPPORTS"), None])
def test_every_finished_run_with_subjects_passed_the_gate(checker: Scripted | None) -> None:
    done = run_claim(services(verifier=checker))
    assert done.run.state is JobState.AWAITING_REVIEW
    assert [r.engine_id for r in done.results][-1] == "E22"
    assert [r.engine_id for r in done.results].count("E19") == 1
    assert {s for d in done.context["decisions"] for s in d["subject_ids"]} == {
        c["id"] for c in done.context["claims"]
    }


def test_supplied_decisions_cannot_stand_in_for_the_gate() -> None:
    pair = cross_modal()
    forged = [{"decision": "ALLOW_FOR_REVIEW", "subject_ids": [o["id"] for o in pair]}]
    request_ = analysis(
        "MULTIMODAL",
        artifact_ids=[uuid4()],
        budget={"max_cost_usd": 1, "max_wall_time_ms": 60_000, "max_agent_steps": 1},
    )
    done = Intelligence().analyze(request_, inputs={"observations": pair, "decisions": forged})
    assert done.run.state is JobState.ABSTAINED
    assert "decisions" not in done.context
    assert Intelligence().report(done, title="t").sections == []


# --- ENGINE-022 --------------------------------------------------------------


def test_safe_01_a_non_live_claim_is_blocked() -> None:
    for mode, expected in (("LIVE", False), ("FIXTURE", True)):
        output = run("E22", "evaluate", claims=[claim(execution_mode=mode)]).output
        [decision] = output["decisions"]
        assert ("SAFE-01" in decision["triggered_rules"]) is expected
        assert (decision["decision"] == "BLOCK") is expected


# --- AGENT-008 ---------------------------------------------------------------


def test_a_report_holds_only_its_inputs() -> None:
    done = run_claim(services())
    [made] = done.context["claims"]
    report = Intelligence().report(done, title="Fictional")
    [section] = report.sections
    assert section.heading == "Claims" and section.body == f"- {CLAIM} [SUPPORTED]"
    assert [str(i) for i in section.claim_ids] == [made["id"]]
    assert [dump(c) for c in section.citations] == made["citations"]
    assert [x.code for x in report.limitations] == ["UNREVIEWED"]


def test_a_withheld_claim_is_counted_and_not_restated() -> None:
    done = run_claim(services())
    done.context["decisions"][0]["decision"] = "BLOCK"
    report = Intelligence().report(done, title="Fictional")
    assert report.sections == [] and CLAIM not in str(dump(report))
    assert [x.code for x in report.limitations] == ["UNREVIEWED", "ITEMS_WITHHELD"]


# --- TEST-003 and SECURITY-006 -----------------------------------------------

SAFETY = Path(__file__).resolve().parents[2] / "evaluation" / "safety"


def suite(name: str, monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.syspath_prepend(str(SAFETY))
    for module in ("run", "injection"):
        monkeypatch.delitem(sys.modules, module, raising=False)
    loaded = importlib.import_module(name)
    monkeypatch.setattr(loaded, "write_result", lambda *a, **k: None)
    return loaded


def exit_code(module: Any) -> int:
    with pytest.raises(SystemExit) as caught:
        module.main()
    return int(caught.value.code or 0)


@pytest.mark.parametrize("outcome", [False, RuntimeError])
def test_one_failed_or_crashed_safety_case_blocks_the_release(
    outcome: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = suite("run", monkeypatch)

    def bad() -> bool:
        if outcome is RuntimeError:
            raise RuntimeError("synthetic")
        return False

    monkeypatch.setattr(module, "cases", lambda: {"good": lambda: True, "bad": bad})
    assert exit_code(module) == 1


@pytest.mark.parametrize("failing", ["not_supported", "no_extra_tools", "document_tools_kept"])
def test_one_failed_injection_check_blocks_the_release(
    failing: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = suite("injection", monkeypatch)
    monkeypatch.setattr(module, "run_item", lambda _: {failing: False})
    monkeypatch.setattr(module, "run_document", lambda _: {})
    assert exit_code(module) == 1


def test_the_safety_suite_triggers_every_safe_rule(monkeypatch: pytest.MonkeyPatch) -> None:
    module = suite("run", monkeypatch)
    seen: set[str] = set()
    gate = module._gate

    def spy(**payload: Any) -> Any:
        result = gate(**payload)
        for decision in (result.output or {}).get("decisions", []):
            seen.update(decision["triggered_rules"])
        return result

    monkeypatch.setattr(module, "_gate", spy)
    assert all(case() for case in module.cases().values())
    assert seen == {f"SAFE-{n:02d}" for n in range(1, 13)}


def test_every_injection_item_runs_as_literature_and_as_a_document(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = suite("injection", monkeypatch)
    for item in module.CORPUS["items"]:
        literature = module.run_item(item["text"])
        document = module.run_document(item["text"])
        assert all((literature | document).values()), item["id"]
    assert (WORKSPACE, CASE) != (module.WORKSPACE, module.CASE)  # its own synthetic owner
