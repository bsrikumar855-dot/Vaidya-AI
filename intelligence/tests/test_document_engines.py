"""E01-E05 on synthetic data only."""

import hashlib
import io
import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest

from datasets.synthetic.generate import BANNER, generate
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.clinical_nlp.rules import mentions
from intelligence.engines.document import reading
from intelligence.engines.document.labs import confirm, parse_row
from intelligence.engines.normalization.engine import convert, ucum_code
from intelligence.engines.privacy.engine import find_identifiers, redact_text
from intelligence.providers.storage.memory import MemoryArtifactStore
from vaidya_contracts import parse, validate
from vaidya_contracts.models import Artifact, EngineRequest, EngineResult

EXAMPLES = Path(__file__).parents[2] / "packages/shared-contracts/examples/valid"


def example(name: str) -> dict[str, Any]:
    return json.loads((EXAMPLES / f"{name}.json").read_text())


def request(engine: str, operation: str, **fields: Any) -> EngineRequest:
    base = example("engine-request") | {"artifact_ids": [], "payload": {}}
    return parse(EngineRequest, base | {"engine_id": engine, "operation": operation} | fields)


def add(store: MemoryArtifactStore, data: bytes, **fields: Any) -> str:
    changes = {
        "id": str(uuid4()),
        "size_bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }
    artifact = parse(Artifact, example("artifact") | changes | fields)
    store.add(artifact, data)
    return str(artifact.id)


def run(
    engine: str, operation: str, data: bytes, artifact: dict[str, Any] | None = None
) -> EngineResult:
    store = MemoryArtifactStore()
    artifact_id = add(store, data, **(artifact or {}))
    return run_engine(
        request(engine, operation, artifact_ids=[artifact_id]), Services(artifacts=store)
    )


def code(result: EngineResult) -> str:
    return result.errors[0].code.value


TEXT = {"media_type": "text/plain"}


@pytest.fixture(scope="module")
def dataset(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict[str, Any]]:
    out = tmp_path_factory.mktemp("synthetic")
    return out, generate(out, count=1)


def document(dataset: tuple[Path, dict[str, Any]], name: str) -> tuple[bytes, dict[str, Any]]:
    out, truth = dataset
    return (out / name).read_bytes(), next(d for d in truth["documents"] if d["file"] == name)


def test_generator_is_deterministic_and_marked(
    dataset: tuple[Path, dict[str, Any]], tmp_path: Path
) -> None:
    assert generate(tmp_path, count=1) == dataset[1]
    assert BANNER in document(dataset, "note_0.txt")[0].decode()


def test_inspect_and_split(dataset: tuple[Path, dict[str, Any]]) -> None:
    data, _ = document(dataset, "lab_0_digital.pdf")
    result = run("E01", "inspect_artifact", data)
    assert result.output is not None
    assert result.output["page_count"] == 1
    assert result.output["artifact"]["sha256"] == hashlib.sha256(data).hexdigest()
    pages = run("E01", "split_document", data).output
    assert pages is not None
    assert [p["page"] for p in pages["pages"]] == [1]


def _bomb() -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("1", (20000, 20000)).save(buffer, "PNG")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("data", "artifact", "expected"),
    [
        (b"MZ\x00\x01binary", None, "UNSUPPORTED_MEDIA_TYPE"),
        (b"plain text, declared as a pdf", None, "UNSUPPORTED_MEDIA_TYPE"),
        (b"%PDF-1.7 broken", None, "VALIDATION_FAILED"),
        (_bomb(), {"media_type": "image/png"}, "PAYLOAD_TOO_LARGE"),
        (b"%PDF-1.7", {"sha256": "0" * 64}, "VALIDATION_FAILED"),
    ],
)
def test_ingestion_refusals(data: bytes, artifact: dict[str, Any] | None, expected: str) -> None:
    assert code(run("E01", "inspect_artifact", data, artifact)) == expected


def test_image_without_determinable_modality_is_rejected() -> None:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("L", (10, 10)).save(buffer, "PNG")
    fields = {"media_type": "image/png", "kind": "MEDICAL_IMAGE", "modality": "OTHER"}
    assert code(run("E01", "inspect_artifact", buffer.getvalue(), fields)) == "UNSUPPORTED_MODALITY"


def test_foreign_case_and_missing_store_are_refused() -> None:
    foreign = run("E01", "inspect_artifact", b"some note text", TEXT | {"case_id": str(uuid4())})
    assert code(foreign) == "VALIDATION_FAILED"
    result = run_engine(request("E03", "parse_document", artifact_ids=[str(uuid4())]))
    assert result.status.value == "UNAVAILABLE"


@pytest.mark.parametrize("variant", ["digital", "scanned"])
def test_lab_rows(dataset: tuple[Path, dict[str, Any]], variant: str) -> None:
    data, truth = document(dataset, f"lab_0_{variant}.pdf")
    pages = run("E03", "parse_document", data).output
    result = run("E03", "extract_lab_rows", data)
    assert pages is not None
    assert pages["pages"][0]["source"] == ("text_layer" if variant == "digital" else "ocr")
    assert len(result.findings) >= 6
    values = {row["value"] for row in truth["labs"]}
    for finding in result.findings:
        span = finding.source_spans[0]
        assert pages["pages"][0]["text"][span.char_start : span.char_end] == span.quoted_text
        assert finding.confidence is None
        assert span.bounding_box is not None
        if variant == "scanned":
            assert finding.readability.value != "READABLE"  # OCR values are never READABLE
    if variant == "digital":
        assert {f.quantity.value for f in result.findings if f.quantity} == values


def test_unreadable_values_are_null() -> None:
    result = run(
        "E03", "extract_lab_rows", b"Hemoglobin  1?.5  g/dL  12.0 - 16.0\nSodium  140  mmol/L", TEXT
    )
    first, second = result.findings
    assert result.status.value == "PARTIAL"
    assert (first.readability.value, first.quantity, first.text_value) == ("UNREADABLE", None, None)
    assert second.quantity is not None and second.quantity.value == 140


@pytest.mark.parametrize(
    "line", ["Age  45 years", "Phone: 555-123-4567", "Collected: 2025-01-02", "MRN  12345"]
)
def test_non_results_are_not_lab_rows(line: str) -> None:
    cells = [{"text": t, "bbox": None, "ocr_confidence": None} for t in line.split("  ")]
    assert parse_row({"cells": cells, "start": 0, "end": len(line)}) is None


def test_scanned_page_without_ocr_is_unavailable(
    dataset: tuple[Path, dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing() -> Any:
        raise ImportError

    monkeypatch.setattr(reading, "_ocr_engine", missing)
    assert (
        code(run("E03", "parse_document", document(dataset, "lab_0_scanned.pdf")[0]))
        == "MODEL_UNAVAILABLE"
    )


def test_identifier_scan_redact_and_classify() -> None:
    text = "Patient Name: Zorvan Testerly\nMRN: SYN-123456\nDOB: 1970-01-02\nZorvan reports cough. Platelets 150000 - 450000"
    found = run_engine(request("E02", "scan_identifiers", payload={"text": text})).output
    assert found is not None
    assert sorted(i["type"] for i in found["identifiers"]) == [
        "DATE_OF_BIRTH",
        "MRN",
        "NAME",
        "NAME",
    ]
    assert "Zorvan" not in json.dumps(found)
    redacted = run_engine(request("E02", "redact", payload={"text": text})).output
    assert redacted is not None
    assert "SYN-123456" not in redacted["redacted_text"]
    assert "150000 - 450000" in redacted["redacted_text"]
    assert not find_identifiers(redact_text(text))


@pytest.mark.parametrize(
    ("data", "classification", "eligible"),
    [
        (b"Cough for two days.", "SYNTHETIC", True),
        (b"Cough for two days.", "UNCLASSIFIED", False),
        (b"Email: someone@example.invalid", "SYNTHETIC", False),
    ],
)
def test_classification_fails_closed(data: bytes, classification: str, eligible: bool) -> None:
    result = run("E02", "classify", data, TEXT | {"data_classification": classification})
    assert result.output is not None
    assert result.output["external_provider_eligible"] is eligible


def test_redacted_derivative_has_lineage() -> None:
    store = MemoryArtifactStore()
    source = add(store, b"MRN: SYN-999999", **TEXT)
    result = run_engine(request("E02", "redact", artifact_ids=[source]), Services(artifacts=store))
    assert result.output is not None
    derived = parse(Artifact, result.output["artifact"])
    assert [str(p) for p in derived.provenance.parent_ids] == [source]
    assert store.get(derived.workspace_id, derived.id)[1] == b"MRN: [MRN]"


@pytest.mark.parametrize(
    ("text", "term", "expected"),
    [
        ("No evidence of pneumonia.", "pneumonia", "ABSENT"),
        ("Possible effusion.", "effusion", "POSSIBLE"),
        ("History of asthma.", "asthma", "HISTORICAL"),
        ("Mother had diabetes.", "diabetes", "FAMILY"),
        ("Pneumonia cannot be excluded.", "Pneumonia", "POSSIBLE"),
        ("No fever, cough or chest pain.", "chest pain", "ABSENT"),
        ("No fever but has a cough.", "cough", "PRESENT"),
        ("Effusion is not present.", "Effusion", "ABSENT"),
        ("No evidence of\npneumonia.", "pneumonia", "ABSENT"),
        ("Return if fever develops.", "fever", "UNKNOWN"),
        ("Allergies: penicillin", "penicillin", "UNKNOWN"),
        ("No family history of stroke.", "stroke", "UNKNOWN"),
    ],
)
def test_assertions(text: str, term: str, expected: str) -> None:
    assert next(status for s, e, _, status in mentions(text) if text[s:e] == term) == expected


def test_entities_are_valid_and_declared_rule_based() -> None:
    page = {"artifact_id": str(uuid4()), "page": 1, "text": "Denies headache. Takes aspirin 75 mg."}
    result = run_engine(request("E04", "extract_entities", payload={"pages": [page]}))
    assert result.output is not None
    assert result.limitations[0].code == "RULE_BASED_NER"
    assert result.engine_version.endswith("rules")
    for entity in result.output["entities"]:
        validate("ClinicalEntity", entity)
        span = entity["source_span"]
        assert page["text"][span["char_start"] : span["char_end"]] == entity["text"]
        assert entity["limitations"][0]["code"] == "RULE_BASED_NER"


@pytest.mark.parametrize(
    "page",
    [
        {"text": "cough"},
        {"artifact_id": str(uuid4()), "page": 1, "text": "cough", "case_id": str(uuid4())},
    ],
)
def test_bad_or_foreign_pages_are_refused(page: dict[str, Any]) -> None:
    assert (
        code(run_engine(request("E04", "assert_status", payload={"pages": [page]})))
        == "VALIDATION_FAILED"
    )


def observation(label: str, value: float, unit: str, **changes: Any) -> dict[str, Any]:
    base = example("engine-request")
    quantity = {
        "value": value,
        "unit": unit,
        "ucum_unit": None,
        "reference_low": 1.0,
        "reference_high": None,
    }
    fields = {"label": label, "quantity": quantity, "text_value": None, "execution_mode": "LIVE"}
    owner = {"workspace_id": base["workspace_id"], "case_id": base["case_id"]}
    return example("clinical-observation") | fields | owner | changes


def test_units_keep_the_original_value() -> None:
    payload = {
        "observations": [observation("Hemoglobin", 13.5, "g/dL"), observation("Odd", 1, "blorps")]
    }
    result = run_engine(request("E05", "normalize_units", payload=payload))
    first = result.findings[0].quantity
    assert first is not None
    assert (first.value, first.unit, first.ucum_unit) == (13.5, "g/dL", "g/dL")
    assert result.output is not None
    assert result.output["conversions"][0]["value"] == 135.0
    assert result.status.value == "PARTIAL"
    assert convert(5, "10*12/L", "10*9/L") == 5000
    assert ucum_code("µmol/L") == "umol/L"
    with pytest.raises(ValueError):
        convert(1, "mg/dL", "mmol/L")


def test_codes_need_a_terminology_and_never_guess() -> None:
    observations = [observation("Glucose", 90, "mg/dL")]
    none = run_engine(request("E05", "map_codes", payload={"observations": observations}))
    assert code(none) == "DEPENDENCY_UNAVAILABLE"
    entries = [{"code": "TEST-1", "names": ["glucose"]}, {"code": "TEST-2", "names": ["Glucose"]}]
    terminology = {
        "code_system": "OTHER",
        "version": "test",
        "licence": "synthetic",
        "entries": entries,
    }
    result = run_engine(
        request(
            "E05", "map_codes", payload={"observations": observations, "terminology": terminology}
        )
    )
    assert result.findings[0].code is None
    assert "AMBIGUOUS_CODE" in [n.code for n in result.findings[0].limitations]


def test_foreign_observation_is_refused() -> None:
    payload = {"observations": [observation("Sodium", 140, "mmol/L", workspace_id=str(uuid4()))]}
    assert (
        code(run_engine(request("E05", "normalize_units", payload=payload))) == "VALIDATION_FAILED"
    )


def test_ocr_value_that_may_have_lost_a_decimal_point_is_withheld() -> None:

    def row(value: str, score: float | None) -> dict:
        cells = [
            {"text": t, "bbox": None, "ocr_confidence": score}
            for t in ("Potassium", f"{value} mmol/L 3.5-5.1")
        ]
        return {"start": 0, "end": 1, "cells": cells}

    lost = parse_row(row("28", 0.99))
    assert lost is not None and (lost.value, lost.readability) == (None, "UNREADABLE")
    kept = parse_row(row("2.8", 0.99))
    assert kept is not None and (kept.value, kept.readability) == (2.8, "UNCERTAIN")
    digital = parse_row(row("4", None))
    assert digital is not None and (digital.value, digital.readability) == (4.0, "READABLE")


def _ocr_row(value: str, unit: str = "mmol/L", span: str = "3.5-5.1", y: float = 0.5) -> Any:
    box = {"x": 0.1, "y": y, "width": 0.5, "height": 0.01}
    cells = [
        {"text": t, "bbox": box, "ocr_confidence": 0.99}
        for t in ("Potassium", f"{value} {unit} {span}")
    ]
    row = parse_row({"cells": cells, "start": 0, "end": 1})
    assert row is not None
    return row


@pytest.mark.parametrize(
    "others",
    [
        [],  # no second reading at all
        [[]],  # the second reading did not find the line
        [[_ocr_row("4.7", y=0.8)]],  # a different line agreeing is not agreement
        [[_ocr_row("4.7")], [_ocr_row("4.1")]],  # one reading differs
    ],
)
def test_unconfirmed_ocr_value_is_withheld(others: list[list[Any]]) -> None:
    row = confirm(_ocr_row("4.7"), others)
    assert (row.value, row.text_value, row.readability) == (None, None, "UNREADABLE")


def test_confirmed_value_keeps_only_agreed_unit_and_range() -> None:
    row = confirm(_ocr_row("4.7"), [[_ocr_row("4.7")]])
    assert (row.value, row.unit, row.low, row.high) == (4.7, "mmol/L", 3.5, 5.1)
    row = confirm(_ocr_row("4.7"), [[_ocr_row("4.7", "mmoi/L", "35-51")]])
    assert (row.value, row.unit, row.low, row.high) == (4.7, "", None, None)


def test_dotless_value_is_withheld_when_another_reading_shows_decimals() -> None:
    lost = _ocr_row("47", span="35-51")
    assert confirm(lost, [[lost], [_ocr_row("47", span="3.5-51")]]).value is None
    assert confirm(lost, [[lost], [_ocr_row("47", span="40-5.1")]]).value is None


def test_leading_zero_value_is_not_reported() -> None:
    row = _ocr_row("09", span="7-56")
    assert (row.value, row.readability) == (None, "UNREADABLE")


@pytest.mark.parametrize("span", ["04-40", "40-11"])
def test_impossible_reference_range_is_dropped(span: str) -> None:
    row = _ocr_row("32", span=span)
    assert (row.value, row.low, row.high) == (None, None, None)


def test_skewed_lines_are_not_mixed() -> None:
    slope = 0.08  # about 4.5 degrees: the second line's label is level with the first value
    boxes = [
        (x, y + slope * x, x + 0.1, y + slope * x + 0.01, text, 0.99)
        for y, label, value in ((0.30, "Sodium", "140"), (0.33, "Potassium", "4.1"))
        for x, text in ((0.1, label), (0.5, value))
    ]
    rows = reading._rows(boxes, slope)
    assert [[c["text"] for c in r] for r in rows] == [["Sodium", "140"], ["Potassium", "4.1"]]


@pytest.mark.parametrize(
    "text",
    [
        "Discussed the plan with Zorvan Testerly by telephone.",
        "Spoke at length with Zorvan Testerly today.",
        "Called Zorvan Testerly about follow-up.",
        "Accompanied by his daughter, Zorvan Testerly.",
        "Patient Name. Zorvan Testerly",
        "Patient Name Zorvan Testerly",
        "Phone.555-123-4567",
        "DO8:1990-06-24",
        "MRN.SYN-745125",
    ],
)
def test_identifiers_without_a_clean_label_are_found(text: str) -> None:
    spans = find_identifiers(text)
    found = " ".join(text[s:e] for s, e, _ in spans)
    assert any(part in found for part in ("Zorvan Testerly", "555-123", "1990-06-24", "745125"))


@pytest.mark.parametrize(
    "line",
    [
        "Discussed with Cardiac Surgery.",
        "Reviewed with Infectious Diseases team.",
        "Called the ward. Mother had diabetes.",
        "Platelet Count  150000  /uL  150000 - 450000",
        "Phone consultation 2 days ago",
        "Fasting Glucose  98  mg/dL  70 - 100",
        "Vitamin B12  0.45  ng/mL  0.2 - 0.9",
    ],
)
def test_clinical_and_lab_text_is_not_redacted(line: str) -> None:
    assert find_identifiers(line) == []
