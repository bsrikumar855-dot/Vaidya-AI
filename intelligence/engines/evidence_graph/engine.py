"""E11: a deterministic graph built only from explicit references between records.

Edges point from a record towards what it rests on. A missing reference fails the build.
"""

from typing import Any

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.evidence_graph.records import records
from vaidya_contracts.models import (
    ClinicalClaim,
    ClinicalObservation,
    Contradiction,
    EngineRequest,
    ErrorCode,
    EvidenceChunk,
    EvidenceSource,
)

_STANCE_EDGE = {"SUPPORTS": "SUPPORTED_BY", "CONTRADICTS": "CONTRADICTED_BY"}


def _missing(kind: str, ident: Any) -> EngineFailure:
    return EngineFailure(ErrorCode.NOT_FOUND, f"Referenced {kind} {ident} is missing.")


class EvidenceGraphEngine(BaseEngine):
    engine_id = "E11"

    def operations(self) -> dict[str, Operation]:
        return {"build_graph": self._build, "trace_lineage": self._trace}

    def _artifact(self, request: EngineRequest, artifact_id: Any) -> None:
        if self.services.artifacts is None:
            return
        try:
            artifact, _ = self.services.artifacts.get(request.workspace_id, artifact_id)
        except KeyError:
            raise _missing("artifact", artifact_id) from None
        if artifact.case_id != request.case_id:
            raise _missing("artifact", artifact_id)

    def _build(self, request: EngineRequest) -> Outcome:
        observations = records(request, "observations", ClinicalObservation)
        claims = records(request, "claims", ClinicalClaim)
        chunks = records(request, "evidence", EvidenceChunk)
        sources = records(request, "sources", EvidenceSource)
        contradictions = records(request, "contradictions", Contradiction)
        nodes: dict[str, tuple[str, str]] = {}
        edges: set[tuple[str, str, str]] = set()

        for source in sources:
            nodes[str(source.id)] = ("source", source.title)
        for chunk in chunks:
            if str(chunk.evidence_source_id) not in nodes:
                raise _missing("source", chunk.evidence_source_id)
            nodes[str(chunk.id)] = ("evidence", chunk.section or "passage")
            edges.add((str(chunk.id), str(chunk.evidence_source_id), "PART_OF"))
        for obs in observations:
            nodes[str(obs.id)] = ("observation", obs.label)
            for span in obs.source_spans:
                self._artifact(request, span.artifact_id)
                nodes[str(span.artifact_id)] = ("artifact", "artifact")
                edges.add((str(obs.id), str(span.artifact_id), "DERIVED_FROM"))
            if obs.model_run_id:
                nodes[str(obs.model_run_id)] = ("model_run", "model run")
                edges.add((str(obs.id), str(obs.model_run_id), "PRODUCED_BY"))
        for claim in claims:
            nodes[str(claim.id)] = ("claim", claim.text[:120])
            for obs_id in claim.observation_ids:
                if nodes.get(str(obs_id), ("",))[0] != "observation":
                    raise _missing("observation", obs_id)
                edges.add((str(claim.id), str(obs_id), "BASED_ON"))
            for cite in claim.citations:
                if nodes.get(str(cite.evidence_chunk_id), ("",))[0] != "evidence":
                    raise _missing("evidence chunk", cite.evidence_chunk_id)
                nodes[str(cite.id)] = ("citation", cite.integrity_status.value)
                kind = _STANCE_EDGE.get(cite.stance.value, "CITES")
                edges.add((str(claim.id), str(cite.id), kind))
                edges.add((str(cite.id), str(cite.evidence_chunk_id), "QUOTES"))
        for item in contradictions:
            nodes[str(item.id)] = ("contradiction", item.contradiction_type.value)
            for member in item.member_ids:
                if str(member) not in nodes:
                    raise _missing("contradiction member", member)
                edges.add((str(item.id), str(member), "INVOLVES"))

        return Outcome(
            output={
                "nodes": [{"id": k, "type": t, "label": v} for k, (t, v) in sorted(nodes.items())],
                "edges": [{"source": s, "target": t, "type": k} for s, t, k in sorted(edges)],
            },
            requires_review=False,
        )

    def _trace(self, request: EngineRequest) -> Outcome:
        graph, start = request.payload.get("graph"), request.payload.get("node_id")
        try:
            ids = {n["id"] for n in graph["nodes"]}  # type: ignore[index]
            edges = [(e["source"], e["target"], e["type"]) for e in graph["edges"]]  # type: ignore[index]
        except (TypeError, KeyError) as exc:
            raise InputValidationError("payload.graph must hold nodes and edges") from exc
        if not isinstance(start, str):
            raise InputValidationError("payload.node_id must be a string")
        if start not in ids:
            raise _missing("node", start)
        if any(s not in ids or t not in ids for s, t, _ in edges):
            raise InputValidationError("payload.graph has a dangling edge")
        seen, queue, used = {start}, [start], set()
        while queue:
            node = queue.pop(0)
            # Follow lineage downwards, and pull in every contradiction that involves this node.
            out = [e for e in edges if e[0] == node]
            conflicts = [e for e in edges if e[1] == node and e[2] == "INVOLVES"]
            for edge in out + conflicts:
                used.add(edge)
                for other in edge[:2]:
                    if other not in seen:
                        seen.add(other)
                        queue.append(other)
        return Outcome(
            output={
                "path_nodes": sorted(seen),
                "path_edges": [{"source": s, "target": t, "type": k} for s, t, k in sorted(used)],
            },
            requires_review=False,
        )
