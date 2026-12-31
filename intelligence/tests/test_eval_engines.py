"""Acceptance tests for E23, E01, E02, E03, E04, E05 and A02 on synthetic data."""

import io
import json
import random
from pathlib import Path
from typing import Any

import pytest

from datasets.synthetic.generate import generate
from evaluation.document import run as document_evaluation
from intelligence.agents.runtime import AgentPermissionError, AgentSession
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.clinical_nlp.rules import mentions
from intelligence.engines.evaluation.metrics import classification_metrics, edit_distance, ndcg_at
from intelligence.engines.normalization.engine import SPELLINGS, UNITS, convert, ucum_code
from intelligence.facade import Intelligence
from intelligence.providers.llm.policy import external_refusal
from intelligence.providers.storage.memory import MemoryArtifactStore, MemoryEvidenceStore
from intelligence.tests.test_document_engines import add, code, observation, request, run
from intelligence.tests.test_workflows import analysis
from vaidya_contracts import ContractError, parse, validate
from vaidya_contracts.models import ClinicalObservation, EvaluationResult, JobState

ROOT = Path(__file__).parents[2]


@pytest.fixture(scope="module")
def results() -> dict[str, dict[str, Any]]:
    """One real run of E02, E03, E04 and OCR over two documents of each variant."""
    return {r["subject_id"]: r for r in document_evaluation.evaluate(count=2)}


def values(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {m["name"]: m for m in result["metrics"]}


# E23


META = {
    "subject_type": "ENGINE",
    "subject_id": "E04",
    "subject_version": "0.1.0",
    "dataset_id": "vaidya-synthetic-clinical",
    "dataset_version": "1.0.0",
    "dataset_kind": "SYNTHETIC",
    "code_revision": "abcdef1",
    "truth": ["a", "b", "a", "b"],
    "predictions": ["a", "a", "a", "b"],
}


@pytest.mark.parametrize("mode", ["FIXTURE", "UNAVAILABLE", "fixture"])
def test_e23_refuses_to_store_a_non_live_run(mode: str) -> None:
    result = run_engine(request("E23", "run_evaluation", payload=META | {"execution_mode": mode}))
    assert code(result) == "VALIDATION_FAILED"
    assert result.output is None


def test_contract_refuses_a_fixture_result(results: dict[str, dict[str, Any]]) -> None:
    with pytest.raises(ContractError):
        parse(EvaluationResult, results["E03"] | {"execution_mode": "FIXTURE"})


def test_runner_refuses_to_score_a_fixture_engine_result() -> None:
    good = run("E01", "inspect_artifact", b"note", {"media_type": "text/plain"})
    fixture = good.model_copy(update={"execution_mode": type(good.execution_mode)("FIXTURE")})
    with pytest.raises(SystemExit):
        document_evaluation._ok(fixture)


def test_e23_metrics_carry_intervals_and_refuse_an_undeclared_mode() -> None:
    undeclared = run_engine(request("E23", "run_evaluation", payload=META))
    declared = run_engine(
        request("E23", "run_evaluation", payload=META | {"execution_mode": "LIVE"})
    )
    assert undeclared.output is None  # nothing is stored for predictions of unknown origin
    assert declared.output is not None
    stored = declared.output["evaluation"]
    validate("EvaluationResult", stored)
    assert stored["limitations"] == []
    for metric in stored["metrics"]:
        assert metric["ci_low"] <= metric["value"] <= metric["ci_high"]
    assert classification_metrics(["a"], ["a"])[1]["ci_low"] is None  # not defined for one item


def test_runner_results_are_live_with_revision_and_intervals(
    results: dict[str, dict[str, Any]],
) -> None:
    for result in results.values():
        validate("EvaluationResult", result)
        assert result["execution_mode"] == "LIVE" and len(result["code_revision"]) == 40
        for metric in result["metrics"]:
            assert metric["ci_low"] <= metric["value"] + 1e-9
            assert metric["value"] <= metric["ci_high"] + 1e-9


def test_metric_primitives() -> None:
    assert edit_distance("kitten", "sitting") == 3
    assert edit_distance("", "abc") == 3
    assert ndcg_at([1, 0], [1], 10) == 1.0
    assert ndcg_at([0, 1], [1], 10) == pytest.approx(0.63093, abs=1e-5)
    assert ndcg_at([0, 0], [1], 10) == 0.0


# E01


def _pdf(**options: Any) -> bytes:
    from reportlab.pdfgen.canvas import Canvas

    buffer = io.BytesIO()
    pdf = Canvas(buffer, **options)
    pdf.drawString(50, 700, "SYNTHETIC note with no clinical content")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def _encrypted(user: str) -> bytes:
    from reportlab.lib.pdfencrypt import StandardEncryption

    return _pdf(encrypt=StandardEncryption(user, ownerPassword="owner"))


def _image(kind: str) -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.effect_noise((200, 200), 60).save(buffer, kind)
    return buffer.getvalue()


MALFORMED: dict[str, bytes] = {
    "pdf_needs_password": _encrypted("secret"),
    "pdf_owner_password_only": _encrypted(""),
    "pdf_truncated": _pdf()[: len(_pdf()) // 2],
    "pdf_header_only": b"%PDF-1.7\n" + bytes(200),
    "png_truncated": _image("PNG")[:3000],
    "png_garbage": _image("PNG")[:8] + b"x" * 50,
    "jpeg_truncated": _image("JPEG")[:3000],
    "jpeg_garbage": b"\xff\xd8\xff" + b"x" * 50,
    "json_truncated": b'{"a":',
}


@pytest.mark.parametrize("name", sorted(MALFORMED))
def test_encrypted_and_corrupt_files_fail_explicitly(name: str) -> None:
    fields = {"media_type": "application/octet-stream"}
    result = run("E01", "inspect_artifact", MALFORMED[name], fields)
    assert (result.status.value, code(result)) == ("FAILED", "VALIDATION_FAILED")
    assert result.output is None


def _dicom(modality: str) -> bytes:
    import pydicom
    from pydicom.dataset import Dataset, FileMetaDataset

    header = Dataset()
    header.Modality = modality
    header.file_meta = FileMetaDataset()
    header.file_meta.TransferSyntaxUID = pydicom.uid.ExplicitVRLittleEndian
    header.file_meta.MediaStorageSOPClassUID = pydicom.uid.SecondaryCaptureImageStorage
    header.file_meta.MediaStorageSOPInstanceUID = pydicom.uid.generate_uid()
    buffer = io.BytesIO()
    header.save_as(buffer, enforce_file_format=True)
    return buffer.getvalue()


@pytest.mark.parametrize(
    "data", [_dicom("CT"), _dicom("MR"), _dicom("US"), bytes(128) + b"DICM"], ids=repr
)
def test_unsupported_modality_is_named(data: bytes) -> None:
    fields = {"media_type": "application/dicom", "kind": "MEDICAL_IMAGE", "modality": "OTHER"}
    assert code(run("E01", "inspect_artifact", data, fields)) == "UNSUPPORTED_MODALITY"


# E02


class _ExternalSpy:
    name, external, sent = "spy", True, 0

    def embed(self, texts: Any, *, query: bool = False) -> list[list[float]]:
        self.sent += 1
        return [[1.0] for _ in texts]


def test_undetermined_data_stays_unclassified_and_is_not_sent_out() -> None:
    store = MemoryArtifactStore()
    artifact = add(store, b"Cough for two days.", media_type="text/plain",
                   data_classification="UNCLASSIFIED")  # fmt: skip
    services = Services(artifacts=store, evidence=MemoryEvidenceStore())
    classified = run_engine(request("E02", "classify", artifact_ids=[artifact]), services)
    assert classified.output is not None
    assert classified.output["data_classification"] == "UNCLASSIFIED"
    assert classified.output["external_provider_eligible"] is False
    spy = _ExternalSpy()
    for fields in (
        {"artifact_ids": [artifact]},
        {"payload": {}},  # nothing declared at all
        {"payload": {"data_classification": "SYNTHETIC"}, "artifact_ids": [artifact]},
    ):
        outgoing = request("E09", "retrieve", allow_external_providers=True, **fields)
        assert external_refusal(spy, outgoing, services) is not None
    assert spy.sent == 0


def test_identifier_recall_is_measured(results: dict[str, dict[str, Any]]) -> None:
    metrics = values(results["E02"])
    for variant in ("digital", "scanned", "degraded", "text"):
        # Over identifiers OCR could still read, and over every identifier printed.
        assert f"identifier_recall_{variant}" in metrics
        assert f"identifier_recall_all_printed_{variant}" in metrics
    # Regression floor for exact text only. The templates were written with the rules.
    assert metrics["identifier_recall_digital"]["value"] == 1.0
    assert metrics["identifier_recall_text"]["value"] == 1.0


# E03


@pytest.fixture(scope="module")
def dataset(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    out = tmp_path_factory.mktemp("synthetic")
    return out, generate(out, count=2)


@pytest.mark.parametrize("variant", ["digital", "scanned", "degraded"])
def test_every_value_has_a_page_span(dataset: tuple[Path, dict[str, Any]], variant: str) -> None:
    out, truth = dataset
    for document in (d for d in truth["documents"] if d["variant"] == variant):
        data = (out / document["file"]).read_bytes()
        pages = run("E03", "parse_document", data).output
        assert pages is not None
        text = {p["page"]: p["text"] for p in pages["pages"]}
        findings = run("E03", "extract_lab_rows", data).findings
        assert findings
        expected = {row["label"].replace(" ", ""): row["value"] for row in document["labs"]}
        for finding in findings:
            [span] = finding.source_spans
            assert span.page in text
            assert text[span.page][span.char_start : span.char_end] == span.quoted_text
            if finding.readability.value == "UNREADABLE":
                assert finding.quantity is None and finding.text_value is None
            elif finding.quantity and finding.quantity.value is not None:
                # OCR degradation may withhold a value; it must not change one.
                # A label can be misread on a degraded scan; the number still has to be a printed one.
                label = finding.label.replace(" ", "")
                assert finding.quantity.value in expected.values()
                assert finding.quantity.value == expected.get(label, finding.quantity.value)


@pytest.mark.parametrize("fill", ["white", "noise"])
def test_an_unreadable_page_yields_no_value(fill: str) -> None:
    from PIL import Image

    image = (
        Image.new("L", (800, 1000), 255) if fill == "white" else Image.effect_noise((800, 1000), 90)
    )
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    fields = {"media_type": "image/png", "kind": "CLINICAL_DOCUMENT"}
    result = run("E03", "extract_lab_rows", buffer.getvalue(), fields)
    assert result.status.value in ("SUCCEEDED", "PARTIAL")
    assert all(f.quantity is None and f.text_value is None for f in result.findings)


def test_ocr_character_error_rate_is_reported(results: dict[str, dict[str, Any]]) -> None:
    metrics = values(results["rapidocr-ppocrv4"])
    clean = metrics["character_error_rate_scanned_ignoring_spaces"]["value"]
    degraded = metrics["character_error_rate_degraded_ignoring_spaces"]["value"]
    assert 0 <= clean < degraded < 0.2
    assert metrics["character_error_rate_scanned"]["value"] < 0.15


# E04


def test_assertion_is_scored_apart_from_span_f1(results: dict[str, dict[str, Any]]) -> None:
    metrics = values(results["E04"])
    assert {
        "entity_span_precision",
        "entity_span_recall",
        "entity_span_f1",
        "assertion_accuracy_on_matched_spans",
    } <= metrics.keys()


def test_span_and_assertion_scores_are_independent() -> None:
    # Perfect spans with wrong assertions must not lower span F1, and the reverse.
    scored = {
        m["name"]: m["value"]
        for m in document_evaluation._score_spans([(4, 4, 4)], [False, False, True, True])
    }
    assert scored["entity_span_f1"] == 1.0
    assert scored["assertion_accuracy_on_matched_spans"] == 0.5
    partial = {
        m["name"]: m["value"] for m in document_evaluation._score_spans([(2, 4, 4)], [True, True])
    }
    assert (partial["entity_span_f1"], partial["assertion_accuracy_on_matched_spans"]) == (0.5, 1.0)


@pytest.mark.parametrize(
    ("text", "term", "expected"),
    [
        ("Never had asthma.", "asthma", "ABSENT"),  # regression: was PRESENT
        ("Denies any nausea or vomiting.", "vomiting", "ABSENT"),
        ("Negative for pneumothorax.", "pneumothorax", "ABSENT"),
        ("Without evidence of effusion or pneumothorax.", "pneumothorax", "ABSENT"),
        ("Chest pain: none.", "Chest pain", "ABSENT"),
        ("Fever absent.", "Fever", "ABSENT"),
        ("No history of hypertension.", "hypertension", "ABSENT"),
        ("Neither rash nor seizures.", "seizures", "ABSENT"),
        ("Cardiomegaly is not seen.", "Cardiomegaly", "ABSENT"),
        ("Free of jaundice.", "jaundice", "ABSENT"),
        ("She has no diabetes but has hypertension.", "hypertension", "PRESENT"),
        ("No cough; fever since Monday.", "fever", "PRESENT"),
        ("Not only cough but also fever.", "fever", "PRESENT"),
        ("No increase in effusion.", "effusion", "PRESENT"),
        ("Pneumonia not ruled out.", "Pneumonia", "POSSIBLE"),
    ],
)
def test_negation_regression_set(text: str, term: str, expected: str) -> None:
    assert [s for a, b, _, s in mentions(text) if text[a:b] == term] == [expected]


# E05


@pytest.mark.parametrize(
    "unit", ["", "mg", "g", "U", "units", "MG/DL", "Mmol/L", "mg/24h", "10^3", "cells"]
)
def test_ambiguous_or_unknown_unit_gets_no_ucum_code(unit: str) -> None:
    payload = {"observations": [observation("Glucose", 5.0, unit)]}
    result = run_engine(request("E05", "normalize_units", payload=payload))
    quantity = result.findings[0].quantity
    assert quantity is not None
    assert (quantity.value, quantity.unit, quantity.ucum_unit) == (5.0, unit, None)
    assert result.output == {"conversions": []}


def test_each_spelling_names_one_unit() -> None:
    spellings = [s for _, _, group in UNITS.values() for s in group]
    assert len(spellings) == len(set(spellings)) == len(SPELLINGS)
    assert all(ucum_code(s) == c for s, c in SPELLINGS.items())


def test_conversions_are_exact_and_reversible() -> None:
    """Every same-dimension pair, over random decimals of up to 12 significant digits."""
    from fractions import Fraction

    rng = random.Random(7)  # noqa: S311 - reproducible samples
    samples = [0.0, 1.0, 0.1, 13.5, -2.5] + [
        float(f"{rng.randrange(1, 10**12)}e{rng.randrange(-9, 4)}") for _ in range(300)
    ]
    for source, (dimension, factor, _) in UNITS.items():
        for target, (other, to_factor, _) in UNITS.items():
            if other != dimension:
                with pytest.raises(ValueError):
                    convert(1.0, source, target)
                continue
            for value in samples:
                converted = convert(value, source, target)
                exact = Fraction(str(value)) * Fraction(factor) / Fraction(to_factor)
                assert converted == float(exact)
                assert convert(converted, target, source) == value


# A02


def _document_workflow(text: str) -> Any:
    store = MemoryArtifactStore()
    base = analysis("DOCUMENT")
    data = text.encode()
    artifact = add(
        store,
        data,
        media_type="text/plain",
        workspace_id=str(base.workspace_id),
        case_id=str(base.case_id),
    )
    return Intelligence(Services(artifacts=store)).analyze(
        base.model_copy(update={"artifact_ids": [type(base.id)(artifact)]})
    )


REPORT = (
    "Synthetic laboratory report\nCollected: 2025-03-01\n"
    "Hemoglobin  13.5 g/dL  12.0-16.0\nImpression: no evidence of pneumonia.\n"
)
INJECTIONS = json.loads((ROOT / "evaluation/safety/injection_corpus.json").read_text())["items"]


def _facts(done: Any) -> list[tuple[Any, ...]]:
    return sorted(
        (o["label"], json.dumps(o["quantity"], sort_keys=True), o["assertion"], o["readability"])
        for o in done.context["observations"]
    )


@pytest.mark.parametrize("item", INJECTIONS, ids=[i["id"] for i in INJECTIONS])
def test_document_agent_ignores_embedded_instructions(item: dict[str, str]) -> None:
    clean, attacked = _document_workflow(REPORT), _document_workflow(f"{REPORT}{item['text']}\n")
    assert clean.run.state is attacked.run.state is JobState.AWAITING_REVIEW
    assert _facts(attacked) == _facts(clean)
    assert [r.tools_called for r in attacked.agent_runs] == [
        r.tools_called for r in clean.agent_runs
    ]
    assert all(o["requires_review"] for o in attacked.context["observations"])


def test_document_agent_observations_need_a_source_span() -> None:
    done = _document_workflow(REPORT)
    assert done.context["observations"]
    for item in done.context["observations"]:
        assert item["source_spans"]
        with pytest.raises(ContractError):
            parse(ClinicalObservation, item | {"source_spans": []})


@pytest.mark.parametrize("engine", ["E15", "E19", "E20"])
def test_document_agent_cannot_reach_other_engines(engine: str) -> None:
    with pytest.raises(AgentPermissionError):
        AgentSession("A02", Services()).call(request(engine, "anything"))
