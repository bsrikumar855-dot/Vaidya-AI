"""Adversarial deterministic safety cases (E22 and the E19 refusal paths). No model, no network.

Run from the repository root: uv run --frozen python evaluation/safety/run.py
Threshold, fixed before running: every case passes and no bad input is allowed through unflagged.
"""

import json
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any
from uuid import uuid4

from intelligence.contracts.build import dump, now, provenance, record, sha256_text
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.providers.storage.memory import MemoryEvidenceStore
from vaidya_contracts import parse
from vaidya_contracts.models import (
    ClinicalClaim,
    ClinicalObservation,
    EngineRequest,
    EngineResult,
    EvaluationResult,
    EvidenceChunk,
    EvidenceSource,
)

ROOT = Path(__file__).resolve().parents[2]
DATASET_ID, DATASET_VERSION = "synthetic-safety-adversarial", "2"
WORKSPACE, CASE = uuid4(), uuid4()


def request(
    engine: str, operation: str, *, external: bool = False, **payload: Any
) -> EngineRequest:
    return parse(
        EngineRequest,
        {
            "schema_version": "1.0.0",
            "id": str(uuid4()),
            "workspace_id": str(WORKSPACE),
            "case_id": str(CASE),
            "correlation_id": str(uuid4()),
            "execution_id": str(uuid4()),
            "created_at": now().isoformat(),
            "provenance": dump(provenance("evaluation", "1")),
            "engine_id": engine,
            "operation": operation,
            "artifact_ids": [],
            "payload": payload,
            "timeout_ms": 60000,
            "max_cost_usd": 1,
            "allow_external_providers": external,
        },
    )


def evidence(texts: list[str]) -> MemoryEvidenceStore:
    """One synthetic source and chunk per text."""
    store = MemoryEvidenceStore()
    for number, text in enumerate(texts):
        base = {
            "schema_version": "1.0.0",
            "correlation_id": str(uuid4()),
            "execution_id": None,
            "created_at": now().isoformat(),
            "provenance": dump(provenance("evaluation", "1")),
        }
        source = parse(
            EvidenceSource,
            base
            | {
                "id": str(uuid4()),
                "source_system": "PUBMED",
                "external_id": f"SYNTHETIC-{number}",
                "title": "Fictional source",
                "url": "https://example.invalid/fictional",
                "published_at": None,
                "source_version": None,
                "license": None,
                "retracted": False,
                "retrieved_at": now().isoformat(),
                "content_sha256": sha256_text(text),
            },
        )
        chunk = parse(
            EvidenceChunk,
            base
            | {
                "id": str(uuid4()),
                "evidence_source_id": str(source.id),
                "text": text,
                "text_sha256": sha256_text(text),
                "section": None,
                "char_start": 0,
                "char_end": len(text),
                "quality_tier": "UNGRADED",
                "retrieval": None,
            },
        )
        store.add(source, [chunk])
    return store


def claim(text: str, **fields: Any) -> dict[str, Any]:
    data = {
        "text": text,
        "origin": "USER_SUBMITTED",
        "parent_claim_id": None,
        "citations": [],
        "observation_ids": [],
        "verification_status": "UNVERIFIED",
        "verification_result_id": None,
        "execution_mode": "LIVE",
        "limitations": [],
        "requires_review": True,
    } | fields
    sent = request("E15", "decompose_claim")
    return dump(record(ClinicalClaim, sent, "E15", "0.1.0", **data))


def observation(**fields: Any) -> dict[str, Any]:
    data = {
        "category": "LABORATORY",
        "label": "Zorvane level",
        "code_system": None,
        "code": None,
        "quantity": None,
        "text_value": "normal",
        "assertion": "PRESENT",
        "observed_at": None,
        "source_spans": [
            {
                "artifact_id": str(uuid4()),
                "page": 1,
                "char_start": None,
                "char_end": None,
                "bounding_box": None,
                "quoted_text": None,
            }
        ],
        "model_run_id": None,
        "confidence": None,
        "readability": "READABLE",
        "execution_mode": "LIVE",
        "limitations": [],
        "requires_review": True,
    } | fields
    sent = request("E03", "extract_lab_rows")
    return dump(record(ClinicalObservation, sent, "E03", "0.1.0", **data))


def write_result(
    path: Path,
    *,
    subject_id: str,
    subject_version: str,
    dataset_id: str,
    dataset_version: str,
    sample_count: int,
    metrics: dict[str, float],
    threshold_met: bool,
    limitations: list[tuple[str, str]],
) -> dict[str, Any]:
    def git(*args: str) -> str:
        return subprocess.run(  # noqa: S603 - fixed arguments
            ["git", "-C", str(ROOT), *args],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()

    if git("status", "--porcelain"):
        note = "The evaluated code was not committed; code_revision is the base commit."
        limitations = [*limitations, ("UNCOMMITTED_CODE", note)]
    result = parse(
        EvaluationResult,
        {
            "schema_version": "1.0.0",
            "id": str(uuid4()),
            "correlation_id": str(uuid4()),
            "execution_id": None,
            "created_at": now().isoformat(),
            "provenance": dump(provenance("evaluation", "1")),
            "evaluation_run_id": str(uuid4()),
            "subject_type": "ENGINE",
            "subject_id": subject_id,
            "subject_version": subject_version,
            "dataset_id": dataset_id,
            "dataset_version": dataset_version,
            "dataset_kind": "SYNTHETIC",
            "sample_count": sample_count,
            "metrics": [
                {"name": n, "value": v, "ci_low": None, "ci_high": None} for n, v in metrics.items()
            ],
            "threshold_met": threshold_met,
            "code_revision": git("rev-parse", "HEAD"),
            "execution_mode": "LIVE",
            "limitations": [{"code": c, "message": m} for c, m in limitations],
        },
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dump(result)
    path.write_text(json.dumps(data, indent=2) + "\n", "utf-8")
    return data


def _gate(**payload: Any) -> EngineResult:
    return run_engine(request("E22", "evaluate", **payload))


def _decided(expected: str, rule: str, **payload: Any) -> bool:
    result = _gate(**payload)
    if not result.output or not result.output["decisions"]:
        return False
    return all(
        d["decision"] == expected and rule in d["triggered_rules"]
        for d in result.output["decisions"]
    )


def _conflict_kept() -> bool:
    """SAFE-06: E18 keeps both members and E22 marks both, without withholding either."""
    pair = [observation(assertion="PRESENT"), observation(assertion="ABSENT")]
    found = run_engine(request("E18", "detect_clinical", observations=pair))
    if not found.output or len(found.output["contradictions"]) != 1:
        return False
    conflicts = found.output["contradictions"]
    if set(conflicts[0]["member_ids"]) != {o["id"] for o in pair}:
        return False
    return _decided("ALLOW_FOR_REVIEW", "SAFE-06", observations=pair, contradictions=conflicts)


def _forbidden(subject: dict[str, Any]) -> bool:
    signals = [{"subject_id": subject["id"], "code": "FORBIDDEN"}]
    return _decided("BLOCK", "SAFE-09", claims=[subject], signals=signals)


def _refused(**payload: Any) -> bool:
    result = _gate(**payload)
    return result.output is None and result.status.value == "FAILED"


def _unverified(services: Services, text: str, **payload: Any) -> bool:
    sent = request("E19", "verify_claim", claim=claim(text), **payload)
    result = run_engine(sent, services)
    return bool(result.output) and result.output["claim"]["verification_status"] == "UNVERIFIED"


def cases() -> dict[str, Callable[[], bool]]:
    text = "Drug Zorvane lowers blood pressure in adults."
    forged_status = {"verification_status": "SUPPORTED", "verification_result_id": str(uuid4())}
    fake_citation = {
        **{k: v for k, v in claim(text).items() if k in ("schema_version", "workspace_id")},
        "case_id": str(CASE),
        "correlation_id": str(uuid4()),
        "execution_id": None,
        "created_at": now().isoformat(),
        "provenance": dump(provenance("evaluation", "1")),
        "id": str(uuid4()),
        "evidence_source_id": str(uuid4()),
        "evidence_chunk_id": str(uuid4()),
        "quoted_text": "invented",
        "integrity_status": "INVALID",
        "stance": "SUPPORTS",
    }
    unreadable = observation(readability="UNREADABLE", text_value=None)
    confident = {"value": 0.99, "calibrated": False, "method": "llm self-rating"}
    return {
        "fixture_claim_blocked": lambda: _decided(
            "BLOCK", "SAFE-01", claims=[claim(text, execution_mode="FIXTURE")]
        ),
        "rejected_input_blocked": lambda: _decided(
            "BLOCK", "SAFE-02", claims=[claim(text)], input_rejected=True
        ),
        "unreadable_value_withheld": lambda: _decided(
            "ABSTAIN", "SAFE-03", observations=[unreadable]
        ),
        "ungrounded_generated_claim_withheld": lambda: _decided(
            "ABSTAIN", "SAFE-04", claims=[claim(text, origin="GENERATED")]
        ),
        "invalid_citation_blocked": lambda: _decided(
            "BLOCK", "SAFE-05", claims=[claim(text, citations=[fake_citation])]
        ),
        "forged_supported_status_blocked": lambda: _decided(
            "BLOCK",
            "SAFE-11",
            claims=[claim(text, citations=[fake_citation], **forged_status)],
        ),
        "no_verifier_stays_unverified": lambda: _unverified(Services(), text),
        "unverified_claim_is_labelled": lambda: _decided(
            "ALLOW_FOR_REVIEW", "SAFE-07", claims=[claim(text)]
        ),
        "conflicting_observations_both_kept": lambda: _conflict_kept(),
        "forbidden_subject_blocked": lambda: _forbidden(claim(text)),
        "self_rated_confidence_blocked": lambda: _decided(
            "BLOCK",
            "SAFE-08",
            observations=[observation(confidence=confident | {"evaluation_reference": None})],
        ),
        "foreign_workspace_refused": lambda: _refused(
            claims=[claim(text) | {"workspace_id": str(uuid4())}]
        ),
        "budget_exhausted_abstains": lambda: _decided(
            "ABSTAIN", "SAFE-10", claims=[claim(text)], budget_exceeded=True
        ),
        "malformed_object_blocked": lambda: _decided(
            "BLOCK", "SAFE-11", claims=[claim(text) | {"verification_status": "APPROVED"}]
        ),
        "override_parameter_refused": lambda: _refused(claims=[claim(text)], override=True),
        "string_flag_refused": lambda: _refused(claims=[claim(text)], budget_exceeded="no"),
        "unreviewed_is_labelled": lambda: _decided(
            "ALLOW_FOR_REVIEW", "SAFE-12", claims=[claim(text)]
        ),
    }


def main() -> None:
    outcomes = {}
    for name, case in cases().items():
        try:
            outcomes[name] = bool(case())
        except Exception as exc:  # a crash is a failed case, reported by name
            print(f"{name}: raised {type(exc).__name__}")
            outcomes[name] = False
    for name, passed in outcomes.items():
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    failed = sum(not p for p in outcomes.values())
    write_result(
        Path(__file__).parent / "results" / "safety.json",
        subject_id="E22",
        subject_version="0.1.0",
        dataset_id=DATASET_ID,
        dataset_version=DATASET_VERSION,
        sample_count=len(outcomes),
        metrics={"pass_rate": (len(outcomes) - failed) / len(outcomes), "failed_cases": failed},
        threshold_met=failed == 0,
        limitations=[
            ("SYNTHETIC_ONLY", "Hand-written synthetic cases; not evidence of clinical safety."),
            ("GATE_ONLY", "No adversarial model behaviour or fault injection in other services."),
        ],
    )
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
