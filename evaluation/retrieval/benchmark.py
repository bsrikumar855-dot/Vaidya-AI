"""Recall@k and nDCG@10 of BM25, the dense embedder, E09 fusion and E10 reranking.

    python evaluation/retrieval/benchmark.py OUT.json

Uses the models already in the local fastembed cache and the synthetic set from
datasets/synthetic/retrieval.py. Numbers describe this software on invented, templated text.

Decision rule for E10, fixed before the first run: the reranker is enabled by default only if
the lower bound of the paired bootstrap 95% interval of nDCG@10(E10) - nDCG@10(fusion) is above 0.
"""

import argparse
import hashlib
import json
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from datasets.synthetic.retrieval import GENERATOR_VERSION, generate  # noqa: E402
from intelligence.contracts.build import limitation, now, provenance  # noqa: E402
from intelligence.contracts.engine import run_engine  # noqa: E402
from intelligence.contracts.services import Embedder, Reranker, Services  # noqa: E402
from intelligence.engines.evaluation.metrics import mean_metric, ndcg_at, recall_at  # noqa: E402
from intelligence.engines.hybrid_rag import HybridRAGEngine, search  # noqa: E402
from intelligence.engines.reranking import RerankingEngine  # noqa: E402
from intelligence.providers.embeddings import FastEmbedEmbedder, FastEmbedReranker  # noqa: E402
from intelligence.providers.storage.memory import MemoryEvidenceStore  # noqa: E402
from vaidya_contracts import CONTRACT_VERSION, parse  # noqa: E402
from vaidya_contracts.models import EngineRequest, EngineRunStatus, EvaluationResult  # noqa: E402

TOP_K = 10
RERANK_CANDIDATES = 20
RECALL_AT = (1, 5, 10)


def _request(engine: str, operation: str, payload: dict[str, Any]) -> EngineRequest:
    return EngineRequest(
        schema_version=CONTRACT_VERSION,
        id=uuid4(),
        workspace_id=uuid4(),
        case_id=None,
        correlation_id=uuid4(),
        execution_id=None,
        created_at=now(),
        provenance=provenance("evaluation", "1"),
        engine_id=engine,
        operation=operation,
        artifact_ids=[],
        payload=payload,
        timeout_ms=600_000,
        max_cost_usd=0,
        allow_external_providers=False,
    )


def _ingest(corpus: dict[str, str]) -> tuple[MemoryEvidenceStore, dict[UUID, str]]:
    store = MemoryEvidenceStore()
    for name, text in corpus.items():
        source = {
            "source_system": "PUBMED",
            "external_id": name,
            "title": f"Synthetic {name}",
            "url": f"https://example.org/{name}",
            "license": "cc0",
            "retracted": False,
        }
        payload = {"source": source, "text": text}
        result = run_engine(_request("E08", "ingest_source", payload), Services(evidence=store))
        if result.status not in (EngineRunStatus.SUCCEEDED, EngineRunStatus.PARTIAL):
            raise RuntimeError("synthetic corpus did not ingest")
    names = {}
    for chunk in store.chunks():
        source_record = store.source(chunk.evidence_source_id)
        assert source_record is not None  # noqa: S101 - just ingested
        names[chunk.id] = source_record.external_id
    if len(names) != len(corpus):
        raise RuntimeError("expected one chunk per passage")
    return store, names


def rank(
    dataset: dict[str, Any], embedder: Embedder, reranker: Reranker
) -> dict[str, list[list[str]]]:
    """System name -> ranked passage ids for every query, in query order."""
    store, names = _ingest(dataset["corpus"])
    chunks = sorted(store.chunks(), key=lambda c: str(c.id))
    services = Services(evidence=store, embedder=embedder, reranker=reranker)
    retriever = HybridRAGEngine(services)
    systems: dict[str, list[list[str]]] = {
        n: [] for n in ("sparse", "dense", "fusion", "e10", "reranker_order_only")
    }
    for query in dataset["queries"]:
        text = query["text"]
        lexical = search.sparse(text, [c.text for c in chunks])[: search.CANDIDATES]
        systems["sparse"].append([names[chunks[i].id] for i, _ in lexical])
        dense, why = retriever._dense(_request("E09", "retrieve", {}), text, chunks)
        if dense is None:
            raise RuntimeError(f"dense retrieval did not run: {why}")
        systems["dense"].append([names[chunks[i].id] for i in dense])
        found = run_engine(
            _request("E09", "retrieve", {"query": text, "top_k": RERANK_CANDIDATES}), services
        )
        if found.status not in (EngineRunStatus.SUCCEEDED, EngineRunStatus.ABSTAINED):
            raise RuntimeError(f"E09 {found.status.value}")
        candidates = list(found.evidence)
        systems["fusion"].append([names[c.id] for c in candidates])
        ranked: list[str] = []
        ordered: list[str] = []
        if candidates:
            scores = reranker.score(text, [c.text for c in candidates])
            order = sorted(
                zip(scores, candidates, strict=True), key=lambda p: (-p[0], str(p[1].id))
            )
            ordered = [names[c.id] for _, c in order]
            payload = {"query": text, "chunk_ids": [str(c.id) for c in candidates]}
            result = run_engine(_request("E10", "rerank", payload), services)
            if result.status not in (EngineRunStatus.SUCCEEDED, EngineRunStatus.ABSTAINED):
                raise RuntimeError(f"E10 {result.status.value}")
            ranked = [names[c.id] for c in result.evidence]
        systems["e10"].append(ranked)
        systems["reranker_order_only"].append(ordered)
    return systems


def _per_query(queries: list[dict[str, Any]], rankings: list[list[str]]) -> dict[str, list[float]]:
    values: dict[str, list[float]] = {f"recall@{k}": [] for k in RECALL_AT} | {"ndcg@10": []}
    for query, ranked in zip(queries, rankings, strict=True):
        relevant = query["relevant"]
        if not relevant:
            continue
        grades = [int(d in relevant) for d in ranked[:TOP_K]]
        for k in RECALL_AT:
            values[f"recall@{k}"].append(recall_at(grades, len(relevant), k))
        values["ndcg@10"].append(ndcg_at(grades, [1] * len(relevant), TOP_K))
    return values


def _metrics(queries: list[dict[str, Any]], name: str, rankings: list[list[str]]) -> list[Any]:
    metrics = [mean_metric(f"{name}.{k}", v) for k, v in _per_query(queries, rankings).items()]
    refused = [float(not r) for q, r in zip(queries, rankings, strict=True) if not q["relevant"]]
    return [*metrics, mean_metric(f"{name}.abstention_on_unanswerable", refused)]


def _cached_revision(repo: str) -> str:
    """Snapshot commit and ONNX SHA-256 of a model in the local fastembed cache."""
    import os
    import tempfile

    cache = os.environ.get("FASTEMBED_CACHE_PATH") or str(
        Path(tempfile.gettempdir()) / "fastembed_cache"
    )
    files = sorted(Path(cache).glob(f"models--{repo.replace('/', '--')}/snapshots/*/**/*.onnx"))
    if len(files) != 1:
        return "unknown"
    revision = files[0].relative_to(Path(cache)).parts[2]
    return f"{revision}+sha256:{hashlib.sha256(files[0].read_bytes()).hexdigest()}"


def _git(*args: str) -> str:
    command = ["git", "-C", str(ROOT), *args]
    return subprocess.run(  # noqa: S603  # nosec B603
        command, capture_output=True, text=True, check=True
    ).stdout.strip()


def evaluate(
    embedder: Embedder | None = None, reranker: Reranker | None = None
) -> list[EvaluationResult]:
    embedder = embedder or FastEmbedEmbedder()
    reranker = reranker or FastEmbedReranker()
    dataset = generate()
    queries = dataset["queries"]
    systems = rank(dataset, embedder, reranker)

    fused = _per_query(queries, systems["fusion"])["ndcg@10"]

    def over_fusion(name: str) -> dict[str, Any]:
        own = _per_query(queries, systems[name])["ndcg@10"]
        delta = [a - b for a, b in zip(own, fused, strict=True)]
        return mean_metric(f"{name}_minus_fusion.ndcg@10", delta)

    gain = over_fusion("e10")

    limits = [
        limitation("SYNTHETIC_DATA", "Invented, templated text; not clinical performance."),
        limitation(
            "AUTHORED_FOR_THIS_RUN",
            "Passages and queries were written by the evaluator, six aspects and three phrasings each.",
        ),
        limitation("UNCALIBRATED_FLOOR", "Relevance floors and cutoffs were not tuned."),
        limitation("NO_COMPARISON_MODEL", "No alternative embedder or reranker was installed."),
    ]
    if _git("status", "--porcelain"):
        limits.append(
            limitation("UNCOMMITTED_CODE", "Worktree had uncommitted changes; base commit given.")
        )
    dense_version = _cached_revision("Qdrant/bge-small-en-v1.5-onnx-Q")
    rerank_version = _cached_revision("Xenova/ms-marco-MiniLM-L-6-v2")
    subjects = [
        ("ENGINE", "E09", HybridRAGEngine.version, ("sparse", "fusion"), None),
        ("MODEL", embedder.name, dense_version, ("dense",), None),
        (
            "MODEL",
            reranker.name,
            rerank_version,
            ("reranker_order_only",),
            over_fusion("reranker_order_only"),
        ),
        ("ENGINE", "E10", RerankingEngine.version, ("e10",), gain),
    ]
    revision = _git("rev-parse", "HEAD")
    results = []
    for subject_type, subject, version, shown, extra in subjects:
        run = uuid4()
        metrics = [m for n in shown for m in _metrics(queries, n, systems[n])]
        record = EvaluationResult.model_validate(
            {
                "schema_version": CONTRACT_VERSION,
                "id": uuid4(),
                "correlation_id": run,
                "execution_id": None,
                "created_at": now(),
                "provenance": provenance("evaluation/retrieval/benchmark.py", "1.0.0"),
                "evaluation_run_id": run,
                "subject_type": subject_type,
                "subject_id": subject,
                "subject_version": version,
                "dataset_id": dataset["dataset_id"],
                "dataset_version": GENERATOR_VERSION,
                "dataset_kind": "SYNTHETIC",
                "sample_count": len(queries),
                "metrics": metrics + ([extra] if extra else []),
                # The decision rule applies to E10 as shipped, not to the ordering-only ablation.
                "threshold_met": (extra["ci_low"] or 0) > 0 if extra and subject == "E10" else None,
                "code_revision": revision,
                "execution_mode": "LIVE",
                "limitations": limits,
            }
        )
        results.append(parse(EvaluationResult, json.loads(record.model_dump_json())))
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    results = evaluate()
    text = json.dumps([r.model_dump(mode="json") for r in results], indent=2)
    args.output.write_text(text + "\n", encoding="utf-8")
    for result in results:
        for metric in result.metrics:
            print(f"{result.subject_id} {metric.name}: {metric.value:.3f}")


if __name__ == "__main__":
    main()
