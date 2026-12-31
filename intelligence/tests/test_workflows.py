"""End-to-end workflows over the real engines. LLM providers here are scripted test doubles."""

import copy
import hashlib
import os
from dataclasses import replace
from typing import Any
from uuid import UUID, uuid4

import pytest

from intelligence.agents.runtime import AgentPermissionError, AgentSession
from intelligence.contracts.build import dump, now, provenance, record, sha256_text
from intelligence.contracts.services import LLMResponse, Services
from intelligence.engines.clinical_nlp.rules import mentions
from intelligence.engines.document.labs import parse_row
from intelligence.engines.privacy.engine import find_identifiers, redact_text, unparsed_cues
from intelligence.engines.verification.engine import _substantive
from intelligence.facade import Intelligence
from intelligence.orchestration.graph.checkpoint import CheckpointError, seal
from intelligence.providers.literature.text import looks_like_instructions
from intelligence.providers.storage.checkpoints import (
    JsonFileCheckpointStore,
    MemoryCheckpointStore,
)
from intelligence.providers.storage.memory import MemoryArtifactStore, MemoryEvidenceStore
from vaidya_contracts import CONTRACT_VERSION, validate
from vaidya_contracts.models import (
    AgentRunStatus,
    AnalysisRequest,
    Artifact,
    EngineRequest,
    JobState,
)

WORKSPACE, CASE = uuid4(), uuid4()
CLAIM = "Zorvane lowers blood pressure in adults."
PASSAGE = "In this fictional trial, Zorvane lowers blood pressure in adults over twelve weeks."


def analysis(kind: str, **over: Any) -> AnalysisRequest:
    return AnalysisRequest.model_validate(
        {
            "schema_version": CONTRACT_VERSION,
            "id": uuid4(),
            "workspace_id": WORKSPACE,
            "case_id": CASE,
            "correlation_id": uuid4(),
            "created_at": now(),
            "provenance": provenance("test", "1.0.0"),
            "analysis_type": kind,
            "artifact_ids": [],
            "claim_text": None,
            "question": None,
            "requested_by": uuid4(),
            "idempotency_key": f"test-{uuid4()}",
            "budget": {"max_cost_usd": 1, "max_wall_time_ms": 120_000, "max_agent_steps": 40},
        }
        | over
    )


def engine_request(engine: str, operation: str, payload: dict[str, Any]) -> EngineRequest:
    return record(
        EngineRequest,
        analysis("RESEARCH"),
        "test",
        "1.0.0",
        parents=[],
        artifacts=[],
        engine_id=engine,
        operation=operation,
        artifact_ids=[],
        payload=payload,
        timeout_ms=30_000,
        max_cost_usd=0,
        allow_external_providers=False,
    )


def evidence_store(text: str = PASSAGE) -> MemoryEvidenceStore:
    store = MemoryEvidenceStore()
    source = {
        "source_system": "PUBMED",
        "external_id": "FICTIONAL-1",
        "title": "Fictional Zorvane trial (synthetic test data)",
        "url": "https://example.invalid/fictional-1",
        "license": "CC0",
        "published_at": "2025-01-01",
        "source_version": "1",
        "retracted": False,
        "quality_tier": "RCT",
    }
    result = Intelligence(Services(evidence=store)).run(
        engine_request("E08", "ingest_source", {"source": source, "text": text})
    )
    assert result.status.value in ("SUCCEEDED", "PARTIAL"), result.errors
    return store


class Scripted:
    """Test double for an LLM. It answers with a fixed structure and records what it saw."""

    external = False

    def __init__(self, model: str, answer: Any) -> None:
        self.name = self.model = model
        self.answer = answer
        self.seen: list[str] = []

    def complete_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout_s: float
    ) -> LLMResponse:
        self.seen.append(user)
        return LLMResponse(data=self.answer(user), provider="scripted", model=self.model)


def generator() -> Scripted:
    return Scripted("scripted-generator", lambda _: {"claims": [CLAIM]})


def verifier(label: str, quote: str = PASSAGE) -> Scripted:
    return Scripted(
        "scripted-verifier",
        lambda _: {"labels": [{"passage_id": "p1", "stance": label, "quote": quote}]},
    )


def run_claim(services: Services):
    return Intelligence(services).analyze(analysis("CLAIM_VERIFICATION", claim_text=CLAIM))


@pytest.mark.parametrize(
    ("label", "status"), [("SUPPORTS", "SUPPORTED"), ("CONTRADICTS", "REFUTED")]
)
def test_claim_workflow_reaches_review_with_cited_verdict(label: str, status: str) -> None:
    checker = verifier(label)
    done = run_claim(Services(evidence=evidence_store(), generator=generator(), verifier=checker))
    assert done.run.state is JobState.AWAITING_REVIEW, (done.run.errors, done.step_log)
    [claim] = done.context["claims"]
    assert claim["verification_status"] == status
    assert claim["citations"][0]["integrity_status"] == "VALID"
    assert claim["requires_review"] is True
    states = [e.state.value for e in done.events if e.event_type.value == "state_changed"]
    assert states == ["VALIDATING", "PROCESSING", "VERIFYING", "AWAITING_REVIEW"]
    assert [e.seq for e in done.events] == list(range(1, len(done.events) + 1))
    for run in done.agent_runs:
        validate("AgentRun", dump(run))
    report = Intelligence().report(done, title="Fictional claim check")
    validate("ClinicalReport", dump(report))
    assert report.requires_review and report.review_status.value == "UNREVIEWED"
    assert CLAIM in report.sections[0].body


def test_invented_quote_never_supports_a_claim() -> None:
    done = run_claim(
        Services(
            evidence=evidence_store(),
            generator=generator(),
            verifier=verifier("SUPPORTS", "Zorvane cures everything."),
        )
    )
    assert done.context["claims"][0]["verification_status"] in (
        "UNVERIFIED",
        "INSUFFICIENT_EVIDENCE",
    )


def test_without_a_verifier_the_claim_stays_unverified() -> None:
    done = run_claim(Services(evidence=evidence_store(), generator=generator()))
    assert done.context["claims"][0]["verification_status"] == "UNVERIFIED"


def test_without_any_model_the_workflow_abstains_and_concludes_nothing() -> None:
    done = run_claim(Services(evidence=evidence_store()))
    assert done.run.state is JobState.ABSTAINED
    assert done.context["claims"] == []
    assert done.run.errors[0].code.value == "MODEL_UNAVAILABLE"


def test_cancelled_job_stops_before_the_next_step() -> None:
    intelligence = Intelligence(
        Services(evidence=evidence_store(), generator=generator(), verifier=verifier("SUPPORTS"))
    )
    job = uuid4()
    intelligence.cancel(job)
    done = intelligence.analyze(analysis("CLAIM_VERIFICATION", claim_text=CLAIM), job_id=job)
    assert done.run.state is JobState.CANCELLED and done.results == []


def test_step_budget_stops_the_run_without_a_conclusion() -> None:
    request = analysis(
        "CLAIM_VERIFICATION",
        claim_text=CLAIM,
        budget={"max_cost_usd": 1, "max_wall_time_ms": 60_000, "max_agent_steps": 1},
    )
    done = Intelligence(
        Services(evidence=evidence_store(), generator=generator(), verifier=verifier("SUPPORTS"))
    ).analyze(request)
    assert done.run.state is JobState.ABSTAINED
    assert done.run.errors[-1].code.value == "BUDGET_EXCEEDED"
    assert done.context["claims"][0]["verification_status"] == "UNVERIFIED"


def test_agent_cannot_call_an_engine_it_is_not_permitted() -> None:
    with pytest.raises(AgentPermissionError):
        AgentSession("A06", Services()).call(
            engine_request("E15", "decompose_claim", {"text": CLAIM})
        )


def test_stored_inputs_from_another_workspace_are_refused() -> None:
    foreign = {"workspace_id": str(uuid4()), "case_id": str(CASE)}
    with pytest.raises(ValueError, match="another workspace"):
        Intelligence().analyze(analysis("TIMELINE"), inputs={"observations": [foreign]})


def artifact_for(content: bytes, store: MemoryArtifactStore, media_type: str, name: str) -> UUID:
    item = Artifact.model_validate(
        {
            "schema_version": CONTRACT_VERSION,
            "id": uuid4(),
            "workspace_id": WORKSPACE,
            "case_id": CASE,
            "correlation_id": uuid4(),
            "execution_id": None,
            "created_at": now(),
            "provenance": provenance("test", "1.0.0"),
            "kind": "CLINICAL_DOCUMENT",
            "modality": "DOCUMENT",
            "filename": name,
            "media_type": media_type,
            "size_bytes": len(content),
            "sha256": sha256_text(content.decode("utf-8")),
            "storage_key": f"test/{name}",
            "data_classification": "SYNTHETIC",
            "validation_status": "ACCEPTED",
            "rejection_error": None,
        }
    )
    store.add(item, content)
    return item.id


def test_document_workflow_extracts_source_linked_values_for_review() -> None:
    content = (
        b"Synthetic laboratory report\nCollected: 2025-03-01\n"
        b"Hemoglobin  13.5 g/dL  12.0-16.0\nImpression: no evidence of pneumonia.\n"
    )
    store = MemoryArtifactStore()
    artifact = artifact_for(content, store, "text/plain", "synthetic.txt")
    done = Intelligence(Services(artifacts=store)).analyze(
        analysis("DOCUMENT", artifact_ids=[artifact])
    )
    assert done.run.state is JobState.AWAITING_REVIEW, (done.run.errors, done.step_log)
    [hb] = [o for o in done.context["observations"] if o["category"] == "LABORATORY"]
    assert hb["quantity"]["value"] == 13.5
    assert hb["source_spans"][0]["artifact_id"] == str(artifact)
    assert {r.status for r in done.agent_runs} == {AgentRunStatus.SUCCEEDED}


def test_image_workflow_abstains_without_a_model() -> None:
    done = Intelligence(Services(artifacts=MemoryArtifactStore())).analyze(
        analysis("IMAGE", artifact_ids=[uuid4()])
    )
    assert done.run.state in (JobState.ABSTAINED, JobState.FAILED)
    assert done.context["observations"] == []


@pytest.mark.skipif(
    os.environ.get("VAIDYA_LIVE_LLM") != "1", reason="set VAIDYA_LIVE_LLM=1 to call providers"
)
def test_live_claim_workflow_with_two_different_models() -> None:
    from intelligence.providers.llm import create_provider

    services = Services(
        evidence=evidence_store(),
        generator=create_provider("groq", "openai/gpt-oss-120b"),
        verifier=create_provider("gemini", "gemini-2.5-flash"),
    )
    done = Intelligence(services).analyze(
        analysis("CLAIM_VERIFICATION", claim_text=CLAIM),
        allow_external_providers=True,
        data_classification="SYNTHETIC",
    )
    claim = done.context["claims"][0]
    print(done.run.state.value, claim["verification_status"], done.run.usage)
    assert done.run.state is JobState.AWAITING_REVIEW, (done.run.errors, done.step_log)
    assert claim["verification_status"] == "SUPPORTED"


@pytest.mark.parametrize("role", ["generator", "verifier"])
def test_malformed_model_output_is_rejected_not_concluded(role: str) -> None:
    models = {"generator": generator(), "verifier": verifier("SUPPORTS")}
    models[role] = Scripted(f"scripted-broken-{role}", lambda _: {"unexpected": True})
    done = run_claim(Services(evidence=evidence_store(), **models))
    assert all(c["verification_status"] == "UNVERIFIED" for c in done.context["claims"])
    codes = {e.code.value for r in done.results for e in r.errors}
    assert "MODEL_OUTPUT_INVALID" in codes


def test_scanned_synthetic_pdf_runs_through_the_document_workflow() -> None:
    """Real OCR on a generated image-only page. OCR-read values are never marked READABLE."""
    import io

    from PIL import Image, ImageDraw, ImageFont
    from reportlab.pdfgen import canvas

    image = Image.new("RGB", (1240, 700), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=36)
    for row, line in enumerate(
        ["Synthetic laboratory report", "Hemoglobin   13.5 g/dL   12.0-16.0"]
    ):
        draw.text((60, 60 + row * 90), line, fill="black", font=font)
    png, pdf = io.BytesIO(), io.BytesIO()
    image.save(png, "PNG")
    page = canvas.Canvas(pdf, pagesize=(620, 350))
    from reportlab.lib.utils import ImageReader

    page.drawImage(ImageReader(png), 0, 0, 620, 350)
    page.save()
    content = pdf.getvalue()
    store = MemoryArtifactStore()
    artifact = artifact_for(b"x", store, "application/pdf", "scan.pdf")
    stored, _ = store.get(WORKSPACE, artifact)
    store.add(
        stored.model_copy(
            update={"sha256": hashlib.sha256(content).hexdigest(), "size_bytes": len(content)}
        ),
        content,
    )
    done = Intelligence(Services(artifacts=store)).analyze(
        analysis("DOCUMENT", artifact_ids=[artifact])
    )
    assert done.run.state is JobState.AWAITING_REVIEW, (done.run.errors, done.step_log)
    [hb] = [o for o in done.context["observations"] if o["category"] == "LABORATORY"]
    assert hb["quantity"]["value"] == 13.5
    assert hb["readability"] == "UNCERTAIN"


def test_orchestration_evaluation_and_observability_engines() -> None:
    intelligence = Intelligence(
        Services(evidence=evidence_store(), generator=generator(), verifier=verifier("SUPPORTS"))
    )
    budget = {"max_cost_usd": 1, "max_wall_time_ms": 60_000, "max_agent_steps": 20}
    started = intelligence.run(
        engine_request(
            "E13",
            "start",
            {
                "analysis_type": "CLAIM_VERIFICATION",
                "claim_text": CLAIM,
                "requested_by": str(uuid4()),
                "idempotency_key": "e13-test-0001",
                "budget": budget,
            },
        )
    )
    assert started.output["workflow_run"]["state"] == "AWAITING_REVIEW"
    traced = intelligence.run(
        engine_request(
            "E24", "record_run", {"runs": [dump(started) | {"workspace_id": str(WORKSPACE)}]}
        )
    )
    assert traced.output["spans"][0]["engine_id"] == "E13"
    assert CLAIM not in str(traced.output)
    meta = {
        "subject_type": "ENGINE",
        "subject_id": "E19",
        "subject_version": "0.1.0",
        "dataset_id": "d",
        "dataset_version": "1",
        "dataset_kind": "SYNTHETIC",
        "code_revision": "abcdef1",
    }
    scored = intelligence.run(
        engine_request(
            "E23",
            "run_evaluation",
            meta | {"execution_mode": "LIVE", "truth": ["a", "b"], "predictions": ["a", "a"]},
        )
    )
    assert {m["name"]: m["value"] for m in scored.output["evaluation"]["metrics"]}[
        "accuracy"
    ] == 0.5
    delta = intelligence.run(
        engine_request(
            "E23",
            "compare_runs",
            {"baseline": scored.output["evaluation"], "candidate": scored.output["evaluation"]},
        )
    )
    assert set(delta.output["deltas"].values()) == {0.0}


# Regressions for defects found by the independent safety audit (2026-12-29).


@pytest.mark.parametrize(
    "text",
    [
        "Hypertension - no",
        "Fever: denied",
        "Fever - nil",
        "Neither fever nor cough",
        "Unlikely pneumonia",
        "Pneumonia is unlikely",
    ],
)
def test_negated_or_doubted_problem_is_never_present(text: str) -> None:
    found = [assertion for *_, assertion in mentions(text)]
    assert found and "PRESENT" not in found


@pytest.mark.parametrize(
    ("text", "secret"),
    [
        ("DOB: March 5, 1980", "1980"),
        ("Date of Birth: 5th March 1980", "1980"),
        ("Patient Name: ravi kumar", "kumar"),
        ("Name - Ravi Kumar", "Kumar"),
        ("Pt: Ravi Kumar", "Kumar"),
        ("UHID No: AB1234", "AB1234"),
        ("MRN No. 12345", "12345"),
        ("Aadhaar: 123412341234", "123412341234"),
        ("Mrs. Sunita  Devi", "Devi"),
    ],
)
def test_common_identifier_formats_are_redacted(text: str, secret: str) -> None:
    assert secret not in redact_text(text)


def test_unrecognised_identifier_value_is_reported_and_lab_pt_is_not_a_name() -> None:
    assert unparsed_cues("DOB: the fifth of spring") == 1
    assert redact_text("PT: 12.5 s") == "PT: 12.5 s"


def test_a_short_or_unrelated_quote_cannot_carry_a_verdict() -> None:
    assert not _substantive("the", CLAIM)
    assert not _substantive("The weather was mild all week.", CLAIM)


def test_decomposition_that_drops_a_negation_is_rejected() -> None:
    models = Services(
        evidence=evidence_store(),
        generator=Scripted("scripted-flip", lambda _: {"claims": [CLAIM]}),
        verifier=verifier("SUPPORTS"),
    )
    negated = f"It is not true that {CLAIM}"
    done = Intelligence(models).analyze(analysis("CLAIM_VERIFICATION", claim_text=negated))
    assert all(c["verification_status"] != "SUPPORTED" for c in done.context["claims"])


def test_spend_over_budget_on_the_last_step_abstains() -> None:
    class Costly(Scripted):
        def complete_json(self, *args: object, **kwargs: object) -> LLMResponse:
            return replace(super().complete_json(*args, **kwargs), cost_usd=50.0)

    costly = Costly("scripted-verifier", verifier("SUPPORTS").answer)
    done = run_claim(Services(evidence=evidence_store(), generator=generator(), verifier=costly))
    assert done.run.state is JobState.ABSTAINED


def test_platform_cancel_signal_is_honoured() -> None:
    done = run_claim(
        Services(
            evidence=evidence_store(),
            generator=generator(),
            verifier=verifier("SUPPORTS"),
            cancelled=lambda: True,
        )
    )
    assert done.run.state is JobState.CANCELLED


def test_a_weakly_quoted_objection_never_leaves_the_claim_supported() -> None:
    both = Scripted(
        "scripted-verifier",
        lambda _: {
            "labels": [
                {"passage_id": "p1", "stance": "SUPPORTS", "quote": PASSAGE},
                {"passage_id": "p1", "stance": "CONTRADICTS", "quote": PASSAGE.split()[0]},
            ]
        },
    )
    done = run_claim(Services(evidence=evidence_store(), generator=generator(), verifier=both))
    assert all(c["verification_status"] != "SUPPORTED" for c in done.context["claims"])


# --- checkpoint and resume (ENGINE-013) --------------------------------------

KEY = b"synthetic-test-checkpoint-key"
CLAIMS = [CLAIM, "Zorvane lowers blood pressure over twelve weeks."]
TWO_PART = CLAIM + " It does so in twelve weeks."


class Crash(BaseException):
    """A worker dying mid-call: not an Exception, so no engine can turn it into a result."""


def two_claims() -> Scripted:
    return Scripted("scripted-generator", lambda _: {"claims": CLAIMS})


def dying_verifier(survive: int) -> Scripted:
    checker = verifier("SUPPORTS")
    answer = checker.answer

    def respond(user: str) -> Any:
        if len(checker.seen) > survive:
            raise Crash
        return answer(user)

    checker.answer = respond
    return checker


def durable(store: Any, gen: Scripted, check: Scripted, **over: Any) -> Services:
    return Services(
        evidence=evidence_store(),
        generator=gen,
        verifier=check,
        checkpoints=store,
        checkpoint_key=KEY,
        **over,
    )


def crashed(store: Any, request: AnalysisRequest, survive: int = 1) -> UUID:
    """Run until the verifier call after `survive` successful ones, then die."""
    saved: list[UUID] = []

    class Recording:
        def save(self, workspace_id: UUID, run_id: UUID, data: dict[str, Any]) -> None:
            saved.append(run_id)
            store.save(workspace_id, run_id, data)

        def load(self, workspace_id: UUID, run_id: UUID) -> Any:
            return store.load(workspace_id, run_id)

    services = durable(Recording(), two_claims(), dying_verifier(survive))
    with pytest.raises(Crash):
        Intelligence(services).analyze(request)
    return saved[-1]


def refused(services: Services, request: AnalysisRequest, run_id: UUID) -> str:
    with pytest.raises(CheckpointError) as caught:
        Intelligence(services).resume(request, run_id)
    return caught.value.code.value


@pytest.mark.parametrize("kind", ["memory", "json"])
def test_resume_in_a_new_process_repeats_no_completed_step(kind: str, tmp_path: Any) -> None:
    memory = MemoryCheckpointStore()

    def store() -> Any:
        return memory if kind == "memory" else JsonFileCheckpointStore(tmp_path)

    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store(), request)
    gen, check = two_claims(), verifier("SUPPORTS")
    done = Intelligence(durable(store(), gen, check)).resume(request, run_id)
    assert done.run.state is JobState.AWAITING_REVIEW, (done.run.errors, done.step_log)
    assert done.run.id == run_id
    assert gen.seen == [] and len(check.seen) == 1  # only the lost verification ran
    assert [r.engine_id for r in done.results] == ["E15", "E19", "E19", "E22"]
    assert [e.seq for e in done.events] == list(range(1, len(done.events) + 1))
    assert len(done.context["decisions"]) == 2
    assert all(c["verification_status"] == "SUPPORTED" for c in done.context["claims"])
    for run in done.agent_runs:
        validate("AgentRun", dump(run))
    saved = store().load(WORKSPACE, run_id)["body"]
    validate("WorkflowState", saved["workflow_state"])
    assert saved["state"] == "AWAITING_REVIEW"
    assert refused(durable(store(), gen, check), request, run_id) == "INVALID_STATE_TRANSITION"


def test_resume_after_the_process_is_killed(tmp_path: Any) -> None:
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    child = os.fork()
    if child == 0:  # pragma: no cover - dies without unwinding, like a killed worker
        try:
            dying = Scripted("scripted-verifier", lambda _: os._exit(9))
            store = JsonFileCheckpointStore(tmp_path)
            Intelligence(durable(store, two_claims(), dying)).analyze(request)
        finally:
            os._exit(1)
    assert os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) == 9
    [path] = list((tmp_path / str(WORKSPACE)).glob("*.json"))
    gen, check = two_claims(), verifier("SUPPORTS")
    services = durable(JsonFileCheckpointStore(tmp_path), gen, check)
    done = Intelligence(services).resume(request, UUID(path.stem))
    assert done.run.state is JobState.AWAITING_REVIEW, (done.run.errors, done.step_log)
    assert gen.seen == [] and len(check.seen) == 2


def test_budgets_carry_over_including_the_lost_call() -> None:
    store = MemoryCheckpointStore()
    budget = {"max_cost_usd": 1, "max_wall_time_ms": 60_000, "max_agent_steps": 3}
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART, budget=budget)
    run_id = crashed(store, request)
    gen, check = two_claims(), verifier("SUPPORTS")
    done = Intelligence(durable(store, gen, check)).resume(request, run_id)
    assert done.run.state is JobState.ABSTAINED and check.seen == []
    assert done.run.errors[-1].code.value == "BUDGET_EXCEEDED"
    raised = request.model_copy(
        update={"budget": request.budget.model_copy(update={"max_agent_steps": 40})}
    )
    other = crashed(store, request)
    assert refused(durable(store, gen, check), raised, other) == "VALIDATION_FAILED"


def test_cancelled_runs_are_not_revived() -> None:
    store = MemoryCheckpointStore()
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store, request)
    gen, check = two_claims(), verifier("SUPPORTS")
    intelligence = Intelligence(durable(store, gen, check))
    intelligence.cancel(request.id)
    assert intelligence.resume(request, run_id).run.state is JobState.CANCELLED
    assert check.seen == []
    assert refused(durable(store, gen, check), request, run_id) == "INVALID_STATE_TRANSITION"


def test_resume_refuses_other_owners_unknown_runs_and_missing_key() -> None:
    store = MemoryCheckpointStore()
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store, request)
    services = durable(store, two_claims(), verifier("SUPPORTS"))
    elsewhere = request.model_copy(update={"workspace_id": uuid4()})
    assert refused(services, elsewhere, run_id) == "NOT_FOUND"
    assert refused(services, request.model_copy(update={"case_id": uuid4()}), run_id) == "FORBIDDEN"
    assert refused(services, request, uuid4()) == "NOT_FOUND"
    keyless = replace(services, checkpoint_key=None)
    assert refused(keyless, request, run_id) == "DEPENDENCY_UNAVAILABLE"
    with pytest.raises(CheckpointError):
        Intelligence(keyless).analyze(request)


def test_an_altered_checkpoint_is_refused(tmp_path: Any) -> None:
    store = JsonFileCheckpointStore(tmp_path)
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store, request)
    services = durable(store, two_claims(), verifier("SUPPORTS"))
    good = store.load(WORKSPACE, run_id)
    assert good is not None

    good["body"]["context"]["claims"][1]["verification_status"] = "SUPPORTED"
    store.save(WORKSPACE, run_id, good)
    assert refused(services, request, run_id) == "VALIDATION_FAILED"
    store.save(WORKSPACE, run_id, seal(good["body"], b"not-the-platform-key"))
    assert refused(services, request, run_id) == "VALIDATION_FAILED"
    (tmp_path / str(WORKSPACE) / f"{run_id}.json").write_text("{not json")
    assert refused(services, request, run_id) == "VALIDATION_FAILED"


def test_the_safety_gate_runs_again_and_loaded_records_are_validated() -> None:
    """Even a correctly sealed but forged checkpoint cannot pass a verdict past E22."""
    store = MemoryCheckpointStore()
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store, request)
    good = store.load(WORKSPACE, run_id)
    assert good is not None
    body = good["body"]
    services = durable(store, two_claims(), verifier("SUPPORTS"))

    def resume_with(change: Any) -> Any:
        altered = copy.deepcopy(body)
        change(altered)
        store.save(WORKSPACE, run_id, seal(altered, KEY))
        return Intelligence(services).resume(request, run_id)

    for change in (
        lambda b: b["context"]["claims"][0].update(requires_review=False),
        lambda b: b["context"]["claims"][0].update(workspace_id=str(uuid4())),
    ):
        with pytest.raises(CheckpointError):
            resume_with(change)

    def forge(b: dict[str, Any]) -> None:
        first, second = b["context"]["claims"]
        for key in ("verification_status", "verification_result_id", "citations"):
            second[key] = first[key]  # borrows a verdict that was given for another claim
        b["context"]["decisions"] = [{"decision": "ALLOW_FOR_REVIEW"}]
        b["item"] = 2  # pretend both verifications already ran

    done = resume_with(forge)
    blocked = [d for d in done.context["decisions"] if d["decision"] == "BLOCK"]
    assert [d["subject_ids"] for d in blocked] == [[body["context"]["claims"][1]["id"]]]
    assert done.results[-1].engine_id == "E22"


def test_orchestration_engine_resumes_a_run() -> None:
    store = MemoryCheckpointStore()
    request = analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store, request)
    services = durable(store, two_claims(), verifier("SUPPORTS"))
    payload = {"workflow_run_id": str(run_id), "request": dump(request)}
    envelope = engine_request("E13", "resume", payload)
    done = Intelligence(services).run(envelope)
    assert done.status.value == "SUCCEEDED", done.errors
    assert done.output["workflow_run"]["state"] == "AWAITING_REVIEW"
    again = Intelligence(services).run(envelope)
    assert again.errors[0].code.value == "INVALID_STATE_TRANSITION"
    assert Intelligence().run(envelope).status.value == "UNAVAILABLE"


def test_a_document_run_resumes_from_every_checkpoint() -> None:
    """Regression: a lost call must not exhaust the agent's own step cap."""

    class DiesAt(MemoryCheckpointStore):
        def __init__(self, at: int) -> None:
            super().__init__()
            self.at, self.saves, self.run = at, 0, uuid4()

        def save(self, workspace_id: UUID, run_id: UUID, checkpoint: dict[str, Any]) -> None:
            super().save(workspace_id, run_id, checkpoint)
            self.saves, self.run = self.saves + 1, run_id
            if self.saves == self.at:
                raise Crash

    artifacts = MemoryArtifactStore()
    content = b"Synthetic laboratory report\nHemoglobin  13.5 g/dL  12.0-16.0\n"
    artifact = artifact_for(content, artifacts, "text/plain", "synthetic.txt")
    request = analysis("DOCUMENT", artifact_ids=[artifact])
    for at in range(1, 100):
        store = DiesAt(at)
        services = Services(artifacts=artifacts, checkpoints=store, checkpoint_key=KEY)
        try:
            Intelligence(services).analyze(request)
            break
        except Crash:
            pass
        final = store.load(WORKSPACE, store.run)
        assert final is not None
        if final["body"]["state"] == "AWAITING_REVIEW":
            continue  # died after the run had finished
        done = Intelligence(services).resume(request, store.run)
        assert done.run.state is JobState.AWAITING_REVIEW, (at, done.run.errors)
    assert at > 5


# Defects found by the audit of resume, retraction, cancellation, scans and identifiers.


class Recording:
    """A checkpoint store that remembers which run was saved last."""

    def __init__(self, store: MemoryCheckpointStore) -> None:
        self.store = store
        self.run_id: UUID = uuid4()

    def save(self, workspace_id: UUID, run_id: UUID, data: dict[str, Any]) -> None:
        self.run_id = run_id
        self.store.save(workspace_id, run_id, data)

    def load(self, workspace_id: UUID, run_id: UUID) -> Any:
        return self.store.load(workspace_id, run_id)


def test_source_retracted_during_an_outage_stops_supporting_the_claim() -> None:
    store, request = MemoryCheckpointStore(), analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    recorded = Recording(store)
    services = durable(recorded, two_claims(), dying_verifier(1))
    evidence = services.evidence
    assert evidence is not None
    with pytest.raises(Crash):
        Intelligence(services).analyze(request)
    run_id = recorded.run_id
    for source in list(evidence.sources()):
        kept = [c for c in evidence.chunks() if c.evidence_source_id == source.id]
        evidence.add(source.model_copy(update={"retracted": True}), kept)
    later = replace(durable(store, two_claims(), verifier("SUPPORTS")), evidence=evidence)
    done = Intelligence(later).resume(request, run_id)
    decisions = [d["decision"] for d in done.context["decisions"]]
    assert "ALLOW_FOR_REVIEW" not in decisions


def test_cancel_by_original_job_id_reaches_a_resumed_run() -> None:
    store, request = MemoryCheckpointStore(), analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    job = uuid4()
    recorded = Recording(store)
    services = durable(recorded, two_claims(), dying_verifier(1))
    with pytest.raises(Crash):
        Intelligence(services).analyze(request, job_id=job)
    run_id = recorded.run_id
    check = verifier("SUPPORTS")
    intelligence = Intelligence(durable(store, two_claims(), check))
    answer = check.answer

    def cancel_then_answer(user: str) -> object:
        intelligence.cancel(job)
        return answer(user)

    check.answer = cancel_then_answer
    assert intelligence.resume(request, run_id).run.state.value == "CANCELLED"


@pytest.mark.parametrize("rest", ["mmol/L 3.5-5.1", "-4.5 mmol/L 3.5-5.1", "4,5 mmol/L 3.5-5.1"])
def test_unreadable_ocr_row_does_not_crash(rest: str) -> None:
    cells = [{"text": t, "ocr_confidence": 0.9, "bbox": None} for t in ("Potassium", rest)]
    row = parse_row({"cells": cells, "start": 0, "end": 1})
    assert row is None or row.readability == "UNREADABLE"


def test_clinical_words_are_not_redacted_as_names() -> None:
    text = "Discussed with Blood Bank. Blood pressure 150/90. Discharged from hospital. 2 tablets."
    assert find_identifiers(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "Guidelines state that aspirin does not reduce mortality.",
        "When reviewing 12 trials, no benefit was seen.",
        "A new task force concluded otherwise.",
        "The label supported no such use.",
    ],
)
def test_ordinary_evidence_is_not_read_as_an_instruction(text: str) -> None:
    assert not looks_like_instructions(text)


def test_a_call_lost_in_a_crash_is_charged_an_estimate() -> None:
    store, request = MemoryCheckpointStore(), analysis("CLAIM_VERIFICATION", claim_text=TWO_PART)
    run_id = crashed(store, request)
    done = Intelligence(durable(store, two_claims(), verifier("SUPPORTS"))).resume(request, run_id)
    assert done.run.usage.cost_usd == 0  # scripted calls are free; the estimate is not spend
    saved = list(store.load(request.workspace_id, run_id)["body"].items())
    assert dict(saved)["reserved"] > 0
