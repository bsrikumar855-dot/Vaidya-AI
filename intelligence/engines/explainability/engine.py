"""E21: evidence traces from explicit references. No saliency method exists yet."""

from typing import Any

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.build import dump, limitation
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.evidence_graph.records import records
from vaidya_contracts import ContractError, parse
from vaidya_contracts.models import (
    ClinicalClaim,
    ClinicalObservation,
    EngineRequest,
    ErrorCode,
    EvidenceChunk,
    EvidenceSource,
)


class ExplainabilityEngine(BaseEngine):
    engine_id = "E21"

    def operations(self) -> dict[str, Operation]:
        return {"saliency_map": self._saliency, "evidence_trace": self._trace}

    def _saliency(self, request: EngineRequest) -> Outcome:
        if self.services.model_client is None:
            raise unavailable(ErrorCode.MODEL_UNAVAILABLE, "No model is available to explain.")
        # model-service returns scores only; a map from anything else would be fabricated.
        raise unavailable(ErrorCode.ENGINE_UNAVAILABLE, "No saliency method is available.")

    def _trace(self, request: EngineRequest) -> Outcome:
        raw = request.payload.get("claim")
        if not isinstance(raw, dict):
            raise InputValidationError("payload.claim must be an object")
        try:
            claim = parse(ClinicalClaim, raw)
        except ContractError as exc:
            raise InputValidationError(f"payload.claim: {exc}") from exc
        if (claim.workspace_id, claim.case_id) != (request.workspace_id, request.case_id):
            raise InputValidationError("payload.claim belongs to another workspace or case")
        observations = {o.id: o for o in records(request, "observations", ClinicalObservation)}
        chunks = {c.id: c for c in records(request, "evidence", EvidenceChunk)}
        sources = {s.id: s for s in records(request, "sources", EvidenceSource)}

        def need(table: dict[Any, Any], key: Any, kind: str) -> Any:
            if key not in table:
                raise EngineFailure(ErrorCode.NOT_FOUND, f"Referenced {kind} {key} is missing.")
            return table[key]

        trace: list[dict[str, Any]] = [
            {
                "type": "claim",
                "id": str(claim.id),
                "text": claim.text,
                "verification_status": claim.verification_status.value,
            }
        ]
        for ident in claim.observation_ids:
            o = need(observations, ident, "observation")
            trace.append(
                {
                    "type": "observation",
                    "id": str(o.id),
                    "label": o.label,
                    "model_run_id": str(o.model_run_id) if o.model_run_id else None,
                    "source_spans": [dump(s) for s in o.source_spans],
                }
            )
        for cite in claim.citations:
            chunk = need(chunks, cite.evidence_chunk_id, "evidence chunk")
            source = need(sources, chunk.evidence_source_id, "source")
            if cite.evidence_source_id != source.id:
                raise InputValidationError("a citation names a source that does not hold its chunk")
            trace.append(
                {
                    "type": "citation",
                    "id": str(cite.id),
                    "stance": cite.stance.value,
                    "quoted_text": cite.quoted_text,
                    "quote_found": cite.quoted_text in chunk.text,
                    "evidence_chunk_id": str(chunk.id),
                    "source": {
                        "id": str(source.id),
                        "title": source.title,
                        "url": str(source.url),
                        "retracted": source.retracted,
                    },
                }
            )
        limits = [
            limitation("TRACE_NOT_PROOF", "A trace shows references, not that they are right.")
        ]
        if len(trace) == 1:
            limits.append(limitation("NO_SOURCES", "The claim references no source."))
        return Outcome(output={"trace": trace}, limitations=limits)
