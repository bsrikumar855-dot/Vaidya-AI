"""Retrieval smoke evaluation on a tiny synthetic corpus: recall@k and MRR per retriever.

All text is invented (fictional substances and conditions). The numbers say the code path works;
they say nothing about medical retrieval quality.

    uv run --frozen python evaluation/retrieval/run.py [--out result.json]
"""

import argparse
import json
import subprocess  # nosec B404
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

from intelligence.contracts.build import limitation, now, provenance
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Embedder, Services
from intelligence.engines.hybrid_rag import HybridRAGEngine, search
from intelligence.providers.embeddings import FastEmbedEmbedder
from intelligence.providers.storage.memory import MemoryEvidenceStore
from vaidya_contracts import CONTRACT_VERSION, parse
from vaidya_contracts.models import EngineRequest, EngineRunStatus, EvaluationResult

DATASET_ID, DATASET_VERSION, K = "synthetic-retrieval-smoke", "1", 3

CORPUS = {
    "d01": "Zorvane lowered resting blood pressure in adults with mock hypertension.",
    "d02": "Zorvane caused a dry cough in several participants of the fictional study.",
    "d03": "Quellidine reduced fasting glucose in the invented diabetes cohort.",
    "d04": "Quellidine dosing was stopped when kidney filtration fell in the pretend registry.",
    "d05": "Brimase deficiency produces fatigue and pale skin in the imaginary syndrome.",
    "d06": "Oral brimase replacement restored energy levels after eight weeks.",
    "d07": "Torvel fever presents with a ring shaped rash and aching joints.",
    "d08": "A torvel fever vaccine showed antibody responses in volunteers.",
    "d09": "Lumetin should not be combined with zorvane because drowsiness increases.",
    "d10": "Lumetin improved sleep onset in the made up crossover trial.",
    "d11": "Marrow scans of glint disease show patchy signal in the fictional series.",
    "d12": "Glint disease remission was reported after plasma exchange.",
}
# query -> relevant document ids; an empty set means the corpus cannot answer it
QUERIES: dict[str, set[str]] = {
    "zorvane effect on blood pressure": {"d01"},
    "zorvane adverse effect cough": {"d02"},
    "quellidine fasting glucose": {"d03"},
    "quellidine kidney safety": {"d04"},
    "brimase deficiency symptoms": {"d05"},
    "treatment restoring energy with brimase": {"d06"},
    "torvel fever rash": {"d07"},
    "immunisation against torvel": {"d08"},
    "lumetin zorvane interaction": {"d09"},
    "lumetin for insomnia": {"d10"},
    "imaging findings in glint disease": {"d11"},
    "does plasma exchange help glint disease": {"d12"},
    "orbital mechanics of comets": set(),
    "sourdough hydration ratio": set(),
}


def _request(engine: str, operation: str, payload: dict[str, Any], run: UUID) -> EngineRequest:
    return EngineRequest(
        schema_version=CONTRACT_VERSION,
        id=uuid4(),
        workspace_id=uuid4(),
        case_id=None,
        correlation_id=run,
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


def _score(rankings: dict[str, list[str]]) -> tuple[float, float]:
    recall, mrr = [], []
    for query, relevant in QUERIES.items():
        if not relevant:
            continue
        ranked = rankings[query]
        recall.append(len(relevant & set(ranked[:K])) / len(relevant))
        mrr.append(next((1 / r for r, d in enumerate(ranked, 1) if d in relevant), 0.0))
    return sum(recall) / len(recall), sum(mrr) / len(mrr)


def evaluate(embedder: Embedder | None) -> EvaluationResult:
    run = uuid4()
    store = MemoryEvidenceStore()
    for name, text in CORPUS.items():
        source = {
            "source_system": "PUBMED",
            "external_id": name,
            "title": f"Synthetic {name}",
            "url": f"https://example.org/{name}",
            "license": "cc0",
            "retracted": False,
        }
        payload = {"source": source, "text": text}
        ingested = run_engine(
            _request("E08", "ingest_source", payload, run), Services(evidence=store)
        )
        if ingested.status not in (EngineRunStatus.SUCCEEDED, EngineRunStatus.PARTIAL):
            raise RuntimeError("synthetic corpus did not ingest")
    doc = {c.id: store.source(c.evidence_source_id) for c in store.chunks()}
    ids = {cid: s.external_id for cid, s in doc.items() if s}
    chunks = list(store.chunks())

    reason = "no embedder was supplied"
    probe = HybridRAGEngine(Services(evidence=store, embedder=embedder))
    dense: dict[str, list[str]] | None = None
    found: dict[str, list[str]] = {}
    for query in QUERIES:
        ranked, why = probe._dense(_request("E09", "retrieve", {}, run), query, chunks)
        if ranked is None:
            reason = why
            break
        found[query] = [ids[chunks[i].id] for i in ranked]
    else:
        dense = found

    sparse = {
        q: [ids[chunks[i].id] for i, _ in search.sparse(q, [c.text for c in chunks])]
        for q in QUERIES
    }
    systems = {"sparse": sparse}
    abstained = {"sparse": [q for q in QUERIES if not sparse[q]]}
    if dense is not None:
        services = Services(evidence=store, embedder=embedder)
        hybrid = {}
        for query in QUERIES:
            result = run_engine(
                _request("E09", "retrieve", {"query": query, "top_k": 10}, run), services
            )
            hybrid[query] = [ids[c.id] for c in result.evidence]
        systems |= {"dense": dense, "hybrid": hybrid}
        abstained |= {n: [q for q in QUERIES if not systems[n][q]] for n in ("dense", "hybrid")}

    unanswerable = [q for q, relevant in QUERIES.items() if not relevant]
    metrics = []
    for name, rankings in systems.items():
        recall, mrr = _score(rankings)
        refused = len(set(unanswerable) & set(abstained[name])) / len(unanswerable)
        for metric, value in (
            (f"recall@{K}", recall),
            ("mrr", mrr),
            ("abstention_on_unanswerable", refused),
        ):
            metrics.append(
                {"name": f"{name}.{metric}", "value": value, "ci_low": None, "ci_high": None}
            )

    limits = [
        limitation("SYNTHETIC_DATA", "Invented text; not a measure of clinical performance."),
        limitation("TINY_SAMPLE", "Too few queries for intervals or comparisons."),
        limitation("UNCALIBRATED_FLOOR", "Relevance floors were not tuned."),
    ]
    if dense is None:
        limits.append(
            limitation("DENSE_RETRIEVER_UNAVAILABLE", f"Dense and hybrid not measured: {reason}.")
        )
    root = Path(__file__).parents[2]
    revision = subprocess.run(  # noqa: S603  # nosec B603
        ["git", "-C", str(root), "rev-parse", "HEAD"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    record = EvaluationResult.model_validate(
        {
            "schema_version": CONTRACT_VERSION,
            "id": uuid4(),
            "correlation_id": run,
            "execution_id": None,
            "created_at": now(),
            "provenance": provenance("evaluation.retrieval", "1"),
            "evaluation_run_id": run,
            "subject_type": "ENGINE",
            "subject_id": "E09",
            "subject_version": HybridRAGEngine.version,
            "dataset_id": DATASET_ID,
            "dataset_version": DATASET_VERSION,
            "dataset_kind": "SYNTHETIC",
            "sample_count": len(QUERIES),
            "metrics": metrics,
            "threshold_met": None,
            "code_revision": revision,
            "execution_mode": "LIVE",
            "limitations": limits,
        }
    )
    return parse(EvaluationResult, json.loads(record.model_dump_json()))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="write the result here instead of stdout")
    parser.add_argument("--no-dense", action="store_true", help="skip the local embedding model")
    args = parser.parse_args()
    text = evaluate(None if args.no_dense else FastEmbedEmbedder()).model_dump_json(indent=2)
    if args.out:
        args.out.write_text(text + "\n", encoding="utf-8")
    else:
        print(text)


if __name__ == "__main__":
    main()
