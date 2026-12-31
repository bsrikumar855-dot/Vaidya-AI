"""A04: run searches over approved sources and return passages. It writes no prose."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from intelligence.agents.runtime import AgentPermissionError, AgentSession
from intelligence.contracts.build import dump, error, record
from intelligence.contracts.services import Services
from vaidya_contracts import parse
from vaidya_contracts.models import (
    AgentRun,
    AgentRunStatus,
    EngineRequest,
    EngineResult,
    ErrorCode,
    EvidenceChunk,
)

# The agent's allow-list (registry: agents.yaml) as engine operations.
TOOLS = {
    "search_sources": ("E07", "search_sources"),
    "read_source_metadata": ("E07", "fetch_source"),
    "retrieve_passages": ("E09", "retrieve"),
    "rerank_passages": ("E10", "rerank"),
}


@dataclass(frozen=True)
class ResearchOutcome:
    run: AgentRun
    evidence: tuple[EvidenceChunk, ...]
    queries: tuple[str, ...]

    @property
    def chunk_ids(self) -> tuple[str, ...]:
        return tuple(str(c.id) for c in self.evidence)


class ResearchAgent:
    def __init__(self, services: Services) -> None:
        self.services = services

    def call(
        self, session: AgentSession, base: EngineRequest, tool: str, payload: dict[str, Any]
    ) -> EngineResult | None:
        """The only way this agent reaches an engine. None means budget or timeout."""
        if tool not in TOOLS:
            raise AgentPermissionError(f"A04 has no tool {tool!r}")
        engine, operation = TOOLS[tool]
        return session.call(
            record(
                EngineRequest,
                base,
                "A04",
                "0.1.0",
                engine_id=engine,
                operation=operation,
                artifact_ids=[],
                payload=payload,
                timeout_ms=base.timeout_ms,
                max_cost_usd=base.max_cost_usd,
                allow_external_providers=base.allow_external_providers,
            )
        )

    def run(
        self,
        base: EngineRequest,
        queries: Sequence[str],
        *,
        data_classification: str | None,
        workflow_run_id: UUID,
    ) -> ResearchOutcome:
        """Search, then retrieve, for each query; stop at the first budget or timeout refusal.

        `base` supplies ids, limits and the external-provider permission.
        """
        session = AgentSession("A04", self.services)
        found: dict[str, EvidenceChunk] = {}
        executed: list[str] = []
        classified = {"data_classification": data_classification}
        for query in queries:
            stopped = False
            if self.services.literature:
                searched = self.call(session, base, "search_sources", classified | {"query": query})
                stopped = searched is None
                if searched is not None:
                    executed.append(query)
                    found.update({str(c.id): c for c in searched.evidence})
            if not stopped and self.services.evidence is not None:
                retrieved = self.call(
                    session, base, "retrieve_passages", classified | {"query": query}
                )
                stopped = retrieved is None
                if retrieved is not None:
                    executed += [query] if query not in executed else []
                    passages = list(retrieved.evidence)
                    if passages and self.services.reranker is not None:
                        ranked = self.call(
                            session,
                            base,
                            "rerank_passages",
                            {"query": query, "chunk_ids": [str(c.id) for c in passages]},
                        )
                        stopped = ranked is None
                        # A refused or failed rerank keeps nothing it judged irrelevant.
                        if ranked is not None:
                            passages = list(ranked.evidence)
                    found.update({str(c.id): c for c in passages})
            if stopped:
                break
        run = session.finish(base, workflow_run_id)
        if not found and run.status is AgentRunStatus.SUCCEEDED:
            data = dump(run)
            data["status"] = AgentRunStatus.ABSTAINED.value
            data["errors"].append(
                dump(error(ErrorCode.EVIDENCE_NOT_FOUND, "No evidence was found.", "A04"))
            )
            run = parse(AgentRun, data)
        return ResearchOutcome(run, tuple(found.values()), tuple(executed))
