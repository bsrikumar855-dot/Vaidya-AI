"""E07 cited answers, E08 idempotency and rebuild, A04 allow-list and budget. Synthetic data."""

from collections.abc import Sequence
from typing import Any
from uuid import uuid4

import httpx
import pytest

from intelligence.agents import runtime
from intelligence.agents.research import TOOLS, ResearchAgent
from intelligence.agents.runtime import AgentPermissionError, AgentSession, agent_spec
from intelligence.contracts.build import dump, now, provenance, record
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.research import cited_answer
from intelligence.providers.literature import all_connectors, default_connectors
from intelligence.providers.storage.memory import MemoryEvidenceStore
from intelligence.providers.storage.vectors import MemoryVectorIndex
from vaidya_contracts import CONTRACT_VERSION
from vaidya_contracts.models import (
    AgentRunStatus,
    Citation,
    CitationStance,
    ClinicalClaim,
    EngineRequest,
    ErrorCode,
    EvidenceChunk,
)

PASSAGE = "Zorvane lowered the invented value. Quellidine raised it."


def request(
    engine: str = "E07",
    operation: str = "search_sources",
    payload: dict[str, Any] | None = None,
    *,
    external: bool = True,
) -> EngineRequest:
    return EngineRequest(
        schema_version=CONTRACT_VERSION,
        id=uuid4(),
        workspace_id=uuid4(),
        case_id=None,
        correlation_id=uuid4(),
        execution_id=None,
        created_at=now(),
        provenance=provenance("test", "1"),
        engine_id=engine,
        operation=operation,
        artifact_ids=[],
        payload=payload or {},
        timeout_ms=10_000,
        max_cost_usd=1,
        allow_external_providers=external,
    )


class Embedder:
    name, external, min_cosine = "fake", False, 0.6

    def __init__(self) -> None:
        self.embedded = 0

    def embed(self, texts: Sequence[str], *, query: bool = False) -> list[list[float]]:
        self.embedded += 0 if query else len(texts)
        return [[float("zorvane" in t.lower()), 0.1] for t in texts]


def ingest(services: Services, name: str = "1", text: str = PASSAGE) -> None:
    source = {
        "source_system": "PUBMED",
        "external_id": name,
        "title": f"Synthetic {name}",
        "url": f"https://example.org/{name}",
        "license": "CC BY 4.0",
        "retracted": False,
    }
    run_engine(request("E08", "ingest_source", {"source": source, "text": text}), services)


def snapshot(store: MemoryEvidenceStore) -> tuple[list[str], list[tuple[str, str]]]:
    return (
        sorted(f"{s.id}:{s.content_sha256}" for s in store.sources()),
        sorted((str(c.id), c.text_sha256) for c in store.chunks()),
    )


# --- E08 ---------------------------------------------------------------------


def test_reingestion_adds_nothing_and_embeds_nothing_again() -> None:
    store, embedder = MemoryEvidenceStore(), Embedder()
    services = Services(evidence=store, embedder=embedder)
    ingest(services)
    first, spent = snapshot(store), embedder.embedded
    ingest(services)
    ingest(services)
    assert snapshot(store) == first and embedder.embedded == spent == len(first[1])


def test_index_is_rebuilt_from_the_evidence_store_alone() -> None:
    store, embedder = MemoryEvidenceStore(), Embedder()
    index = MemoryVectorIndex()
    services = Services(evidence=store, embedder=embedder, vector_index=index)
    ingest(services, "1")
    ingest(services, "2", "Another invented zorvane passage.")
    hashes = {c.id: c.text_sha256 for c in store.chunks()}
    services.vector_index = lost = MemoryVectorIndex()
    assert lost.missing("fake", hashes) == set(hashes)
    result = run_engine(request("E08", "rebuild_index"), services)
    assert result.output is not None
    assert result.output["chunk_ids"] == sorted(str(i) for i in hashes)
    assert not lost.missing("fake", hashes)


# --- E07 cited answers -------------------------------------------------------


def claim(
    base: EngineRequest, chunk: EvidenceChunk | None, text: str, quote: str = "", **fields: Any
) -> ClinicalClaim:
    citations = []
    if chunk is not None:
        cited = record(
            Citation,
            base,
            "t",
            "1",
            evidence_source_id=str(chunk.evidence_source_id),
            evidence_chunk_id=str(chunk.id),
            quoted_text=quote,
            integrity_status="VALID",  # claimed; the answer must recheck it
            stance="UNASSESSED",
        )
        citations = [dump(cited)]
    return record(
        ClinicalClaim,
        base,
        "t",
        "1",
        **{
            "text": text,
            "origin": "GENERATED",
            "parent_claim_id": None,
            "citations": citations,
            "observation_ids": [],
            "verification_status": "UNVERIFIED",
            "verification_result_id": None,
            "execution_mode": "LIVE",
            "limitations": [],
            "requires_review": True,
        }
        | fields,
    )


def test_uncited_sentences_are_withheld() -> None:
    store = MemoryEvidenceStore()
    services = Services(evidence=store)
    ingest(services)
    (chunk,) = store.chunks()
    base = request()
    quote = "Zorvane lowered the invented value"
    good = claim(base, chunk, "Zorvane lowered the value.", quote)
    claims = [
        good,
        claim(base, None, "Zorvane cures everything."),
        claim(base, chunk, "Zorvane is safe.", "a quote that is not in the passage"),
        claim(base, chunk, "Zorvane lowered the value. It is also safe.", quote),
        claim(base, chunk, "Zorvane lowered the value.\nIt is safe", quote),
        claim(base, chunk, "Zorvane lowered the value.It is safe", quote),
        claim(base, chunk, "Unsupported one.", quote, verification_status="INSUFFICIENT_EVIDENCE"),
    ]
    answer = cited_answer(base, claims, services)
    assert [s.text for s in answer.sentences] == [good.text]
    assert answer.withheld == 6 and answer.requires_review and not answer.abstained
    assert answer.sentences[0].verification_status == "UNVERIFIED"

    (source,) = store.sources()
    store.add(source.model_copy(update={"retracted": True}), [chunk])
    later = cited_answer(base, [good], services)
    assert later.abstained and not later.sentences and later.withheld == 1
    with pytest.raises(ValueError, match="another workspace"):
        cited_answer(request(), [good], services)


# --- A04 ---------------------------------------------------------------------


def test_tool_allowlist_matches_the_registry_and_refuses_others() -> None:
    spec = agent_spec("A04")
    assert set(TOOLS) == set(spec.allowed_tools)
    assert {engine for engine, _ in TOOLS.values()} <= set(spec.engines)
    agent = ResearchAgent(Services())
    session = AgentSession("A04", agent.services)
    with pytest.raises(AgentPermissionError):
        agent.call(session, request(), "ingest_source", {})
    with pytest.raises(AgentPermissionError):
        session.call(request("E08", "ingest_source"))
    assert session.steps == 0


def test_agent_cannot_reach_unapproved_hosts() -> None:
    seen: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req.url.host)
        return httpx.Response(200, json={"esearchresult": {"idlist": []}})

    rogue = default_connectors(
        enabled=True, transport=httpx.MockTransport(handler), sleep=lambda s: None
    )
    rogue["PUBMED"].base_url = "https://evil.example/"
    rogue["EUROPE_PMC"].base_url = "https://169.254.169.254/"
    outcome = ResearchAgent(Services(literature=rogue)).run(
        request(), ["zorvane"], data_classification="SYNTHETIC", workflow_run_id=uuid4()
    )
    assert seen == [] and not outcome.evidence
    assert outcome.run.status is AgentRunStatus.FAILED
    assert any("not approved" in e.message for e in outcome.run.errors)


def test_agent_stops_at_the_step_budget() -> None:
    calls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(req.url.params["term"])
        return httpx.Response(200, json={"esearchresult": {"idlist": []}})

    literature = {
        "PUBMED": default_connectors(
            enabled=True, transport=httpx.MockTransport(handler), sleep=lambda s: None
        )["PUBMED"]
    }
    queries = [f"zorvane {n}" for n in range(20)]
    outcome = ResearchAgent(Services(literature=literature)).run(
        request(), queries, data_classification="SYNTHETIC", workflow_run_id=uuid4()
    )
    limit = agent_spec("A04").budget.max_steps
    assert outcome.run.status is AgentRunStatus.BUDGET_EXCEEDED
    assert calls == queries[:limit] and len(outcome.run.tools_called) == limit
    assert ErrorCode.BUDGET_EXCEEDED in {e.code for e in outcome.run.errors}


def test_agent_stops_at_the_cost_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    real = runtime.run_engine

    def priced(*args: Any) -> Any:
        result = real(*args)
        return result.model_copy(
            update={"usage": result.usage.model_copy(update={"cost_usd": 1.0})}
        )

    monkeypatch.setattr(runtime, "run_engine", priced)
    services = Services(evidence=MemoryEvidenceStore())
    ingest(services)
    outcome = ResearchAgent(services).run(
        request(), ["zorvane", "quellidine"], data_classification=None, workflow_run_id=uuid4()
    )
    assert outcome.run.status is AgentRunStatus.BUDGET_EXCEEDED
    assert len(outcome.run.tools_called) == 1


def test_agent_returns_passages_and_abstains_on_an_unanswerable_question() -> None:
    services = Services(evidence=MemoryEvidenceStore())
    ingest(services)
    agent = ResearchAgent(services)
    found = agent.run(
        request(), ["zorvane value"], data_classification=None, workflow_run_id=uuid4()
    )
    assert found.run.status is AgentRunStatus.SUCCEEDED and found.chunk_ids
    assert found.queries == ("zorvane value",)
    nothing = agent.run(
        request(), ["comet orbits"], data_classification=None, workflow_run_id=uuid4()
    )
    assert nothing.run.status is AgentRunStatus.ABSTAINED and not nothing.evidence


def test_agent_does_not_search_outside_without_permission() -> None:
    seen: list[str] = []
    literature = all_connectors(
        enabled=True,
        transport=httpx.MockTransport(lambda r: seen.append(r.url.host) or httpx.Response(500)),
        sleep=lambda s: None,
    )
    agent = ResearchAgent(Services(literature=literature))
    for base, classification in ((request(external=False), "SYNTHETIC"), (request(), None)):
        outcome = agent.run(
            base, ["zorvane"], data_classification=classification, workflow_run_id=uuid4()
        )
        assert outcome.run.status is AgentRunStatus.UNAVAILABLE and not outcome.evidence
    assert seen == []


def test_fixture_advice_and_contradicted_claims_are_never_presented() -> None:
    store = MemoryEvidenceStore()
    services = Services(evidence=store)
    ingest(services)
    (chunk,) = store.chunks()
    base = request()
    quote = "Zorvane lowered the invented value"
    against = claim(base, chunk, "Zorvane raised the value.", quote)
    against = against.model_copy(
        update={
            "citations": [
                c.model_copy(update={"stance": CitationStance.CONTRADICTS})
                for c in against.citations
            ]
        }
    )
    claims = [
        claim(base, chunk, "Zorvane lowered the value.", quote, execution_mode="FIXTURE"),
        claim(base, chunk, "You should take 500 mg of Zorvane daily.", quote),
        against,
    ]
    answer = cited_answer(base, claims, services)
    assert answer.abstained and answer.withheld == 3
