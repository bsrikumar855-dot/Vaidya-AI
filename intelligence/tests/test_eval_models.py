"""MODEL-001, MODEL-005, E09 and E10: installed model files, retrieval results, reranking gate.

The retrieval tests need the two fastembed models in the local cache and are skipped otherwise;
nothing is downloaded here.
"""

import hashlib
import os
import re
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Any

import pytest

from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.providers.storage.memory import MemoryEvidenceStore
from intelligence.tests.test_document_engines import code, request

ROOT = Path(__file__).parents[2]
CACHE = Path(
    os.environ.get("FASTEMBED_CACHE_PATH") or Path(tempfile.gettempdir()) / "fastembed_cache"
)
REPOSITORIES = ("Qdrant--bge-small-en-v1.5-onnx-Q", "Xenova--ms-marco-MiniLM-L-6-v2")


def card(name: str) -> str:
    return (ROOT / "docs/model-cards" / name).read_text()


def test_installed_ocr_files_match_the_recorded_checksums() -> None:
    package = pytest.importorskip("rapidocr_onnxruntime")
    files = sorted((Path(package.__file__).parent / "models").glob("*.onnx"))
    recorded = dict(
        re.findall(r"\| `(\S+\.onnx)` \|[^|]+\| `([0-9a-f]{64})`", card(
            "installed-ocr-rapidocr-ppocrv4.md"))
    )  # fmt: skip
    assert recorded == {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}


cached = pytest.mark.skipif(
    not all(list(CACHE.glob(f"models--{r}/snapshots/*/**/*.onnx")) for r in REPOSITORIES),
    reason="retrieval model weights are not in the local cache",
)


@lru_cache(maxsize=1)
def benchmark() -> dict[str, dict[str, Any]]:
    from evaluation.retrieval.benchmark import evaluate

    return {r.subject_id: r.model_dump(mode="json") for r in evaluate()}


def metric(results: dict[str, dict[str, Any]], subject: str, name: str) -> float:
    return next(m["value"] for m in results[subject]["metrics"] if m["name"] == name)


@cached
def test_installed_retrieval_files_match_the_recorded_checksums() -> None:
    text = card("installed-retrieval-bge-minilm.md")
    for repository in REPOSITORIES:
        [weights] = CACHE.glob(f"models--{repository}/snapshots/*/**/*.onnx")
        assert hashlib.sha256(weights.read_bytes()).hexdigest() in text


# Model card row -> (subject, system) in the benchmark results.
ROWS = {
    "BM25 with the E09 coverage floor": ("E09", "sparse"),
    "Embedder alone": ("BAAI/bge-small-en-v1.5", "dense"),
    "E09 fusion": ("E09", "fusion"),
    "Reranker order only, no cutoff": ("Xenova/ms-marco-MiniLM-L-6-v2", "reranker_order_only"),
    "E10 as shipped (cutoff 0.0)": ("E10", "e10"),
}
COLUMNS = ("recall@1", "recall@5", "recall@10", "ndcg@10", "abstention_on_unanswerable")


@cached
def test_recorded_recall_and_ndcg_are_reproduced() -> None:
    text, found = card("installed-retrieval-bge-minilm.md"), benchmark()
    for label, (subject, system) in ROWS.items():
        row = next(line for line in text.splitlines() if line.startswith(f"| {label} |"))
        recorded = [float(cell) for cell in row.strip("|").split("|")[1:]]
        measured = [metric(found, subject, f"{system}.{c}") for c in COLUMNS]
        assert measured == pytest.approx(recorded, abs=0.01)


@cached
def test_reranking_is_enabled_only_if_it_improves_ndcg() -> None:
    """The decision rule is in evaluation/retrieval/benchmark.py and predates the first run."""
    found = benchmark()
    improved = found["E10"]["threshold_met"]
    assert improved is False
    assert metric(found, "E10", "e10.ndcg@10") < metric(found, "E09", "fusion.ndcg@10")


def test_reranking_is_disabled_by_default() -> None:
    assert Services().reranker is None
    sources = [p for d in ("intelligence", "backend") for p in (ROOT / d).rglob("*.py")]
    wired = [
        p
        for p in sources
        if "tests" not in p.parts
        and "embeddings" not in p.parts
        and "FastEmbedReranker" in p.read_text()
    ]
    assert wired == []
    store = MemoryEvidenceStore()
    ingested = run_engine(
        request("E08", "ingest_source", payload={"source": SOURCE, "text": PASSAGE}),
        Services(evidence=store),
    )
    ids = [str(c.id) for c in ingested.evidence]
    result = run_engine(
        request("E10", "rerank", payload={"query": "zorvane", "chunk_ids": ids}),
        Services(evidence=store),
    )
    assert (result.status.value, code(result)) == ("UNAVAILABLE", "MODEL_UNAVAILABLE")


SOURCE = {
    "source_system": "PUBMED",
    "external_id": "s1",
    "title": "Synthetic source",
    "url": "https://example.org/s1",
    "license": "cc0",
    "retracted": False,
}
PASSAGE = "Zorvane lowered resting blood pressure in adults in this fictional trial."


@pytest.mark.parametrize("populated", [False, True])
def test_empty_retrieval_abstains(populated: bool) -> None:
    store = MemoryEvidenceStore()
    services = Services(evidence=store)
    if populated:
        run_engine(
            request("E08", "ingest_source", payload={"source": SOURCE, "text": PASSAGE}), services
        )
    result = run_engine(
        request("E09", "retrieve", payload={"query": "orbital mechanics of comets"}), services
    )
    assert (result.status.value, code(result)) == ("ABSTAINED", "EVIDENCE_NOT_FOUND")
    assert result.evidence == []


def test_ranks_and_scores_are_recorded() -> None:
    services = Services(evidence=MemoryEvidenceStore())
    run_engine(
        request("E08", "ingest_source", payload={"source": SOURCE, "text": PASSAGE}), services
    )
    result = run_engine(
        request("E09", "retrieve", payload={"query": "zorvane blood pressure"}), services
    )
    [chunk] = result.evidence
    assert chunk.retrieval is not None
    assert (chunk.retrieval.sparse_rank, chunk.retrieval.dense_rank) == (1, None)
    assert chunk.retrieval.fused_score == pytest.approx(1 / 61)
    assert chunk.retrieval.query == "zorvane blood pressure"
