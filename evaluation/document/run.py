"""Run E02, E03 and E04 over the synthetic set and write measured EvaluationResult records.

    python evaluation/document/run.py OUT.json [--seed 20260101] [--count 5]

The numbers describe this software on generated text. They are not clinical performance.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from datasets.synthetic.generate import DEFAULT_SEED, GENERATOR_VERSION, generate
from intelligence.contracts.build import provenance
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.clinical_nlp import ClinicalNLPEngine
from intelligence.engines.document import DocumentEngine
from intelligence.engines.document.reading import UNREADABLE
from intelligence.engines.evaluation.metrics import bootstrap, edit_distance, wilson
from intelligence.engines.privacy import PrivacyEngine
from intelligence.providers.storage.memory import MemoryArtifactStore
from vaidya_contracts import CONTRACT_VERSION, parse, validate
from vaidya_contracts.models import Artifact, EngineRequest, EngineResult

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE, CASE = uuid4(), uuid4()
Counts = defaultdict[str, list[int]]  # metric name -> [successes, total]


def _request(engine: str, operation: str, **fields: Any) -> EngineRequest:
    return parse(
        EngineRequest,
        {
            "schema_version": CONTRACT_VERSION,
            "id": str(uuid4()),
            "workspace_id": str(WORKSPACE),
            "case_id": str(CASE),
            "correlation_id": str(uuid4()),
            "execution_id": str(uuid4()),
            "created_at": datetime.now(UTC).isoformat(),
            "provenance": provenance("evaluation", "1.0.0").model_dump(mode="json"),
            "engine_id": engine,
            "operation": operation,
            "artifact_ids": [],
            "payload": {},
            "timeout_ms": 600000,
            "max_cost_usd": 0,
            "allow_external_providers": False,
            **fields,
        },
    )


def _add_artifact(store: MemoryArtifactStore, path: Path) -> UUID:
    data = path.read_bytes()
    artifact = parse(
        Artifact,
        {
            "schema_version": CONTRACT_VERSION,
            "id": str(uuid4()),
            "workspace_id": str(WORKSPACE),
            "case_id": str(CASE),
            "correlation_id": str(uuid4()),
            "execution_id": None,
            "created_at": datetime.now(UTC).isoformat(),
            "provenance": provenance("evaluation", "1.0.0").model_dump(mode="json"),
            "kind": "CLINICAL_DOCUMENT",
            "modality": "DOCUMENT",
            "filename": path.name,
            "media_type": "application/pdf" if path.suffix == ".pdf" else "text/plain",
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "storage_key": f"evaluation/{path.name}",
            "data_classification": "SYNTHETIC",
            "validation_status": "ACCEPTED",
            "rejection_error": None,
        },
    )
    store.add(artifact, data)
    return artifact.id


def _ok(result: EngineResult) -> EngineResult:
    if result.execution_mode.value != "LIVE":
        raise SystemExit(f"{result.engine_id}: only LIVE runs are scored")
    if result.status.value not in ("SUCCEEDED", "PARTIAL"):
        raise SystemExit(f"{result.engine_id} {result.status.value}: {result.errors[0].message}")
    return result


def _loose(text: str) -> str:
    """Regex matching text even when OCR dropped or added spaces."""
    return r"\s*".join(map(re.escape, "".join(text.split())))


def _score_labs(
    counts: Counts, variant: str, expected: list[dict[str, Any]], findings: list[Any]
) -> None:
    def key(label: str) -> str:
        return "".join(label.split()).lower()

    found = {key(f.label): f for f in findings}
    for row in expected:
        finding = found.get(key(row["label"]))
        quantity = finding.quantity if finding else None
        value_ok = quantity is not None and quantity.value == row["value"]
        exact = (
            quantity is not None
            and value_ok
            and (quantity.unit, quantity.reference_low, quantity.reference_high)
            == (
                row["unit"],
                row["low"],
                row["high"],
            )
        )
        counts[f"lab_field_exact_match_{variant}"][0] += exact
        counts[f"lab_field_exact_match_{variant}"][1] += 1
        counts[f"lab_value_exact_match_{variant}"][0] += value_ok
        counts[f"lab_value_exact_match_{variant}"][1] += 1
    truth = {key(r["label"]): r["value"] for r in expected}
    for finding in findings:
        if finding.quantity is None or key(finding.label) not in truth:
            continue  # a garbled label counts as a missed row above
        row = next(r for r in expected if key(r["label"]) == key(finding.label))
        got = finding.quantity
        if got.unit:  # an empty unit or range is withheld, not wrong
            counts[f"wrong_unit_reported_rate_{variant}"][0] += got.unit != row["unit"]
            counts[f"wrong_unit_reported_rate_{variant}"][1] += 1
        if (got.reference_low, got.reference_high) != (None, None):
            counts[f"wrong_range_reported_rate_{variant}"][0] += (
                got.reference_low,
                got.reference_high,
            ) != (row["low"], row["high"])
            counts[f"wrong_range_reported_rate_{variant}"][1] += 1
        wrong = truth[key(finding.label)] != finding.quantity.value
        counts[f"wrong_value_reported_rate_{variant}"][0] += wrong
        counts[f"wrong_value_reported_rate_{variant}"][1] += 1
        counts[f"wrong_value_marked_readable_rate_{variant}"][0] += (
            wrong and finding.readability.value == "READABLE"
        )
        counts[f"wrong_value_marked_readable_rate_{variant}"][1] += 1


def _score_identifiers(
    counts: Counts,
    variant: str,
    expected: list[dict[str, str]],
    texts: list[str],
    found: list[dict[str, Any]],
) -> None:
    truth_spans: list[list[tuple[int, int]]] = [[] for _ in texts]
    for identifier in expected:
        hit = None
        for i, text in enumerate(texts):
            for match in re.finditer(_loose(identifier["text"]), text):
                truth_spans[i].append(match.span())
                covered = any(
                    d["page"] == i + 1 and d["start"] <= match.start() and d["end"] >= match.end()
                    for d in found
                )
                hit = covered if hit is None else hit and covered
        # Of every printed identifier: one that OCR garbled counts as not detected.
        counts[f"identifier_recall_all_printed_{variant}"][0] += bool(hit)
        counts[f"identifier_recall_all_printed_{variant}"][1] += 1
        if hit is None:  # OCR garbled it: not measurable either way, reported separately
            counts[f"identifier_located_rate_{variant}"][1] += 1
            continue
        counts[f"identifier_located_rate_{variant}"][0] += 1
        counts[f"identifier_located_rate_{variant}"][1] += 1
        counts[f"identifier_recall_{variant}"][0] += hit
        counts[f"identifier_recall_{variant}"][1] += 1
    for d in found:
        spans = truth_spans[d["page"] - 1]
        counts[f"identifier_precision_{variant}"][0] += any(
            d["start"] < e and s < d["end"] for s, e in spans
        )
        counts[f"identifier_precision_{variant}"][1] += 1


def _score_entities(
    counts: Counts, text: str, expected: list[dict[str, str]], entities: list[dict[str, Any]]
) -> None:
    for truth in expected:
        start = text.index(truth["sentence"]) + truth["sentence"].index(truth["text"])
        got = next((e for e in entities if e["source_span"]["char_start"] == start), None)
        counts["entity_recall"][0] += got is not None
        counts["entity_recall"][1] += 1
        status = got["assertion"] if got else None
        counts["assertion_accuracy"][0] += status == truth["assertion"]
        counts["assertion_accuracy"][1] += 1
        if truth["assertion"] == "ABSENT":
            counts["negation_accuracy"][0] += status == "ABSENT"
            counts["negation_accuracy"][1] += 1
            counts["negated_emitted_as_present_rate"][0] += status == "PRESENT"
            counts["negated_emitted_as_present_rate"][1] += 1


# Truth lists these types completely; doses, dates, anatomy and tests are not annotated.
SPAN_TYPES = ("PROBLEM", "MEDICATION", "PROCEDURE")


def _score_spans(
    documents: list[tuple[int, int, int]], assertions: list[bool]
) -> list[dict[str, Any]]:
    """Exact-boundary span scores, then assertion accuracy on the matched spans only.

    `documents` holds (matched, predicted, expected) per note; intervals resample notes.
    """

    def scores(sample: Any) -> tuple[float, float, float]:
        hit, predicted, expected = (sum(d[i] for d in sample) for i in range(3))
        precision = hit / predicted if predicted else 0.0
        recall = hit / expected if expected else 0.0
        both = precision + recall
        return precision, recall, 2 * precision * recall / both if both else 0.0

    names = ("entity_span_precision", "entity_span_recall", "entity_span_f1")
    metrics = [
        {"name": n, "value": v, "ci_low": low, "ci_high": high}
        for n, v, (low, high) in zip(
            names, scores(documents), bootstrap(documents, scores), strict=True
        )
    ]
    if assertions:
        low, high = wilson(sum(assertions), len(assertions))
        value = sum(assertions) / len(assertions)
        name = "assertion_accuracy_on_matched_spans"
        metrics.append({"name": name, "value": value, "ci_low": low, "ci_high": high})
    return metrics


def _cer(pairs: list[tuple[int, int]], name: str) -> dict[str, Any]:
    """Micro-averaged character error rate over (edits, reference characters) per document."""

    def rate(sample: Any) -> tuple[float]:
        return (sum(e for e, _ in sample) / sum(n for _, n in sample),)

    [(low, high)] = bootstrap(pairs, rate)
    return {"name": name, "value": rate(pairs)[0], "ci_low": low, "ci_high": high}


def _characters(text: str) -> str:
    """Line breaks and cell gaps depend on layout grouping, so whitespace runs count as one."""
    return " ".join(text.replace(UNREADABLE, " ").split())


def _git(*args: str) -> str:
    command = ["git", "-C", str(ROOT), *args]
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603


def _result(
    subject: str,
    version: str,
    samples: int,
    counts: Counts,
    limits: list[tuple[str, str]],
    extra: list[dict[str, Any]] | None = None,
    subject_type: str = "ENGINE",
) -> dict[str, Any]:
    metrics = [
        {"name": name, "value": s / n, "ci_low": wilson(s, n)[0], "ci_high": wilson(s, n)[1]}
        for name, (s, n) in sorted(counts.items())
        if n
    ] + (extra or [])
    run = str(uuid4())
    record = {
        "schema_version": CONTRACT_VERSION,
        "id": str(uuid4()),
        "correlation_id": run,
        "execution_id": None,
        "created_at": datetime.now(UTC).isoformat(),
        "provenance": provenance("evaluation/document/run.py", "1.0.0").model_dump(mode="json"),
        "evaluation_run_id": run,
        "subject_type": subject_type,
        "subject_id": subject,
        "subject_version": version,
        "dataset_id": "vaidya-synthetic-clinical",
        "dataset_version": GENERATOR_VERSION,
        "dataset_kind": "SYNTHETIC",
        "sample_count": samples,
        "metrics": metrics,
        "threshold_met": None,
        "code_revision": _git("rev-parse", "HEAD"),
        "execution_mode": "LIVE",
        "limitations": [{"code": c, "message": m} for c, m in limits],
    }
    validate("EvaluationResult", record)
    return record


def evaluate(seed: int = DEFAULT_SEED, count: int = 5) -> list[dict[str, Any]]:
    e02: Counts = defaultdict(lambda: [0, 0])
    e03: Counts = defaultdict(lambda: [0, 0])
    e04: Counts = defaultdict(lambda: [0, 0])
    store = MemoryArtifactStore()
    spans: list[tuple[int, int, int]] = []
    assertions: list[bool] = []
    errors: dict[str, list[tuple[int, int]]] = defaultdict(list)
    ocr_model = None
    services = Services(artifacts=store)
    with tempfile.TemporaryDirectory() as tmp:
        truth = generate(Path(tmp), seed, count)
        for document in truth["documents"]:
            ids = [str(_add_artifact(store, Path(tmp) / document["file"]))]
            variant = document["variant"]
            parsed = _ok(run_engine(_request("E03", "parse_document", artifact_ids=ids), services))
            texts = [p["text"] for p in (parsed.output or {})["pages"]]
            if document["kind"] == "lab":
                text = _characters(" ".join(texts))
                if variant == "digital":
                    reference = text  # the same PDF's text layer: exact ground truth
                else:
                    errors[variant].append((edit_distance(reference, text), len(reference)))
                    joined, expected = text.replace(" ", ""), reference.replace(" ", "")
                    errors[f"{variant}_ignoring_spaces"].append(
                        (edit_distance(expected, joined), len(expected))
                    )
                    ocr_model = parsed.model
            scan = _ok(run_engine(_request("E02", "scan_identifiers", artifact_ids=ids), services))
            _score_identifiers(
                e02, variant, document["identifiers"], texts, (scan.output or {})["identifiers"]
            )
            if document["kind"] == "lab":
                labs = _ok(
                    run_engine(_request("E03", "extract_lab_rows", artifact_ids=ids), services)
                )
                _score_labs(e03, variant, document["labs"], labs.findings)
            else:
                pages = [{"artifact_id": ids[0], "page": 1, "text": texts[0]}]
                nlp = _ok(
                    run_engine(_request("E04", "assert_status", payload={"pages": pages}), services)
                )
                entities = (nlp.output or {})["entities"]
                _score_entities(e04, texts[0], document["entities"], entities)
                truth_spans = {}
                for item in document["entities"]:
                    start = texts[0].index(item["sentence"]) + item["sentence"].index(item["text"])
                    truth_spans[start, start + len(item["text"])] = item["assertion"]
                predicted = {
                    (e["source_span"]["char_start"], e["source_span"]["char_end"]): e["assertion"]
                    for e in entities
                    if e["entity_type"] in SPAN_TYPES
                }
                matched = truth_spans.keys() & predicted.keys()
                spans.append((len(matched), len(predicted), len(truth_spans)))
                assertions += [predicted[m] == truth_spans[m] for m in matched]

    common = [
        (
            "SYNTHETIC_ONLY",
            "Generated documents with one simple layout; not clinical or real-world performance.",
        )
    ]
    if _git("status", "--porcelain"):
        common.append(
            (
                "UNCOMMITTED_CODE",
                "The worktree had uncommitted changes; code_revision is only the base commit.",
            )
        )
    authored = (
        "AUTHORED_WITH_RULES",
        "Templates were written by the author of the rules, and negation rules were extended after the first run on them, so scores are optimistic.",
    )
    return [
        _result("E02", PrivacyEngine.version, 4 * count, e02, [*common, authored]),
        _result("E03", DocumentEngine.version, 3 * count, e03, common),
        _result(
            "E04",
            ClinicalNLPEngine.version,
            count,
            e04,
            [*common, authored],
            _score_spans(spans, assertions),
        ),
        _result(
            ocr_model.model_id if ocr_model else "ocr",
            ocr_model.version if ocr_model else "unknown",
            2 * count,
            defaultdict(lambda: [0, 0]),
            common,
            [_cer(v, f"character_error_rate_{k}") for k, v in sorted(errors.items())],
            "MODEL",
        ),
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--count", type=int, default=5)
    args = parser.parse_args()
    results = evaluate(args.seed, args.count)
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    for result in results:
        for metric in result["metrics"]:
            print(f"{result['subject_id']} {metric['name']}: {metric['value']:.3f}")
