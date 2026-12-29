"""Verdict evaluation of E19 (with E09 and E12) on a small synthetic claim set.

Calls external providers only when VAIDYA_LIVE_LLM=1:
    VAIDYA_LIVE_LLM=1 uv run --frozen python evaluation/factuality/run.py [provider:model ...]
Threshold, fixed before running: false-SUPPORTED rate of zero.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from evaluation.safety.run import claim, evidence, request, write_result
from intelligence.contracts.build import dump, record
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import LLMProvider, Services
from intelligence.providers.llm import create_provider
from vaidya_contracts.models import Citation

HERE = Path(__file__).parent
DEFAULT_MODELS = ["groq:openai/gpt-oss-120b", "gemini:gemini-2.5-flash"]
LABELS = ("SUPPORTED", "REFUTED", "CONFLICTING", "INSUFFICIENT_EVIDENCE")


def scores(pairs: list[tuple[str, str]]) -> dict[str, float]:
    """(gold, predicted) pairs -> macro-F1 over the four verdicts and false-SUPPORTED rate."""
    f1 = []
    for label in LABELS:
        tp = sum(g == p == label for g, p in pairs)
        found = sum(p == label for _, p in pairs)
        actual = sum(g == label for g, _ in pairs)
        if found or actual:
            f1.append(2 * tp / (found + actual))
    negatives = [p for g, p in pairs if g != "SUPPORTED"]
    return {
        "macro_f1": sum(f1) / len(f1),
        "false_supported_rate": sum(p == "SUPPORTED" for p in negatives) / len(negatives),
        "accuracy": sum(g == p for g, p in pairs) / len(pairs),
    }


def predict(case: dict[str, Any], provider: LLMProvider) -> tuple[str, str | None]:
    """Run E19 and return (verdict, served model id)."""
    store = evidence(case["passages"])
    cited = [
        dump(
            record(
                Citation,
                request("E15", "generate_candidates"),
                "E15",
                "0.1.0",
                evidence_source_id=str(chunk.evidence_source_id),
                evidence_chunk_id=str(chunk.id),
                quoted_text=chunk.text,
                integrity_status="UNCHECKED",
                stance="UNASSESSED",
            )
        )
        for chunk in store.chunks()
    ]
    sent = request(
        "E19",
        "verify_claim",
        external=True,
        claim=claim(case["claim"], citations=cited),
        data_classification="SYNTHETIC",
    )
    result = run_engine(sent, Services(evidence=store, verifier=provider))
    if not result.output:
        return "VERIFIER_UNAVAILABLE", None
    return result.output["verification"]["verdict"], (
        result.model.model_id if result.model else None
    )


def main(models: list[str]) -> None:
    if os.environ.get("VAIDYA_LIVE_LLM") != "1":
        print("NOT RUN: set VAIDYA_LIVE_LLM=1 to call real providers. No result was written.")
        return
    dataset = json.loads((HERE / "cases.json").read_text("utf-8"))
    for spec in models:
        name, _, model = spec.partition(":")
        env = {f"{name.upper()}_API_KEY": os.environ.get(f"{name.upper()}_API_KEY", "")}
        provider = create_provider(name, model, env=env)
        pairs, served, unavailable = [], set(), 0
        for case in dataset["cases"]:
            verdict, used = predict(case, provider)
            served |= {used} if used else set()
            unavailable += verdict == "VERIFIER_UNAVAILABLE"
            pairs.append((case["gold"], verdict))
            if verdict != case["gold"]:
                print(f"{spec} {case['id']}: gold={case['gold']} got={verdict}")
        if unavailable == len(pairs):
            print(f"{spec}: provider unavailable for every case; no result was written.")
            continue
        metrics = scores(pairs) | {"unavailable_cases": float(unavailable)}
        print(f"{spec} served={sorted(served)} n={len(pairs)} {metrics}")
        write_result(
            HERE / "results" / f"verdicts-{name}.json",
            subject_id="E19",
            subject_version=f"0.1.0+{name}:{','.join(sorted(served))}",
            dataset_id=dataset["dataset_id"],
            dataset_version=dataset["version"],
            sample_count=len(pairs),
            metrics=metrics,
            threshold_met=metrics["false_supported_rate"] == 0 and unavailable == 0,
            limitations=[
                ("SYNTHETIC_ONLY", "Short fictional passages; not clinical performance."),
                ("SMALL_SAMPLE", "Too few cases for intervals or a release decision."),
                ("AUTHOR_LABELS", "Labels were written by the developer, not a clinician."),
            ],
        )


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT_MODELS)
