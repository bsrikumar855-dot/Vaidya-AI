"""Registered workflow graphs. One valid plan exists per analysis type, so planning is a lookup.

A step is (agent, engine, operation, payload builder, items). `items` fans a step out over a list
in the context (for example one verification per claim). `essential` steps end the run when they
produce nothing.
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Context = dict[str, Any]


@dataclass(frozen=True)
class Step:
    step_id: str
    agent: str
    engine: str
    operation: str
    payload: Callable[[Context, Any], dict[str, Any]] = lambda ctx, item: {}
    items: Callable[[Context], list[Any]] = lambda ctx: [None]
    essential: bool = False
    verifying: bool = False


def _observations(ctx: Context, _: Any) -> dict[str, Any]:
    return {"observations": ctx["observations"]}


def _when(key: str) -> Callable[[Context], list[Any]]:
    """Skip the step when the context holds nothing to work on."""
    return lambda ctx: [None] if ctx.get(key) else []


def _clinical_contradictions() -> Step:
    return Step(
        "contradiction",
        "A07",
        "E18",
        "detect_clinical",
        _observations,
        _when("observations"),
        verifying=True,
    )


# Analysis type to the workflow id in docs/architecture/WORKFLOWS.md.
WORKFLOW_IDS = {
    "CLAIM_VERIFICATION": "WF-09",
    "DOCUMENT": "WF-04",
    "IMAGE": "WF-06",
    "RESEARCH": "WF-08",
    "TIMELINE": "WF-12",
    "MULTIMODAL": "WF-11",
    "EVIDENCE_GRAPH": "WF-13",
}

WORKFLOWS: dict[str, tuple[Step, ...]] = {
    "CLAIM_VERIFICATION": (
        Step(
            "decompose",
            "A05",
            "E15",
            "decompose_claim",
            lambda c, _: {"text": c["claim_text"]},
            essential=True,
        ),
        Step(
            "verify",
            "A06",
            "E19",
            "verify_claim",
            lambda c, claim: (
                {"claim": claim}
                | c.get("generator", {"generator_run_id": None, "generator_model": None})
            ),
            lambda c: c.get("claims", []),
            essential=True,
            verifying=True,
        ),
        Step(
            "literature_contradiction",
            "A07",
            "E18",
            "detect_literature",
            lambda c, v: {
                "claim": next(x for x in c["claims"] if x["id"] == v["claim_id"]),
                "supporting": v["supporting_citations"],
                "contradicting": v["contradicting_citations"],
            },
            lambda c: [v for v in c.get("verifications", []) if v["contradicting_citations"]],
            verifying=True,
        ),
    ),
    "DOCUMENT": (
        Step("inspect", "A02", "E01", "inspect_artifact", essential=True),
        Step("classify", "A02", "E02", "classify"),
        Step("parse", "A02", "E03", "parse_document", essential=True),
        Step("lab_rows", "A02", "E03", "extract_lab_rows"),
        Step(
            "entities",
            "A02",
            "E04",
            "extract_entities",
            lambda c, _: {"pages": c["pages"]},
            _when("pages"),
        ),
        Step("normalize", "A02", "E05", "normalize_units", _observations, _when("observations")),
        _clinical_contradictions(),
    ),
    "IMAGE": (
        Step("inspect", "A03", "E01", "inspect_artifact", essential=True),
        Step("suitability", "A03", "E06", "check_suitability", essential=True),
        Step("inference", "A03", "E06", "classify_image", essential=True),
    ),
    "RESEARCH": (
        Step("decompose", "A04", "E09", "decompose_query", lambda c, _: {"query": c["question"]}),
        Step(
            "retrieve",
            "A04",
            "E09",
            "retrieve",
            lambda c, _: {"query": c["question"], "top_k": 8},
            essential=True,
        ),
        Step(
            "rerank",
            "A04",
            "E10",
            "rerank",
            lambda c, _: {"query": c["question"], "chunk_ids": c["chunk_ids"]},
            _when("chunk_ids"),
        ),
    ),
    "TIMELINE": (
        Step("normalize", "A05", "E05", "normalize_units", _observations, essential=True),
        Step("timeline", "A07", "E17", "build_timeline", _observations, essential=True),
        Step("compare", "A07", "E17", "compare_series", _observations),
        _clinical_contradictions(),
    ),
    "MULTIMODAL": (
        Step("link", "A05", "E16", "link_observations", _observations, essential=True),
        Step("summarize", "A05", "E16", "summarize_links", _observations),
        _clinical_contradictions(),
    ),
    "EVIDENCE_GRAPH": (
        Step(
            "graph",
            "A08",
            "E11",
            "build_graph",
            lambda c, _: {
                k: c.get(k, [])
                for k in ("observations", "claims", "evidence", "sources", "contradictions")
            },
            essential=True,
        ),
    ),
}
