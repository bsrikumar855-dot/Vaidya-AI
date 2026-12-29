"""E12 Citation Integrity: deterministic existence, verbatim, hash and retraction checks."""

import re
from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome, unavailable
from intelligence.contracts.build import limitation, sha256_text
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.contracts.services import EvidenceStore
from vaidya_contracts import parse
from vaidya_contracts.models import Citation, EngineRequest, ErrorCode


def _squash(text: str) -> str:
    return " ".join(text.split())


class CitationIntegrityEngine(BaseEngine):
    engine_id = "E12"

    def operations(self) -> dict[str, Operation]:
        return {"check_citations": self._check}

    def check_readiness(self) -> Readiness:
        if self.services.evidence is None:
            return Readiness(ready=False, reasons=("E12 has no evidence store",))
        return Readiness(ready=True)

    def _check(self, request: EngineRequest) -> Outcome:
        store = self.services.evidence
        if store is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No evidence store is configured.")
        raw = request.payload.get("citations")
        if not isinstance(raw, list) or not raw or len(raw) > 500:
            raise InputValidationError("citations must list 1 to 500 citations")
        checked: list[Citation] = []
        reasons: dict[str, str] = {}
        unknown = 0
        for item in raw:
            try:
                citation = parse(Citation, item)
            except Exception as exc:  # do not echo quoted text
                raise InputValidationError("a citation does not match the contract") from exc
            if (citation.workspace_id, citation.case_id) != (
                request.workspace_id,
                request.case_id,
            ):
                raise InputValidationError("a citation belongs to another workspace or case")
            reason, retraction_unknown = self._reason(store, citation)
            unknown += retraction_unknown
            data: dict[str, Any] = citation.model_dump(mode="json")
            data["integrity_status"] = "INVALID" if reason else "VALID"
            checked.append(parse(Citation, data))
            if reason:
                reasons[str(citation.id)] = reason
        limitations = []
        if reasons:
            limitations.append(
                limitation("CITATION_INVALID", f"{len(reasons)} citation(s) failed integrity.")
            )
        if unknown:
            limitations.append(
                limitation(
                    "RETRACTION_UNKNOWN",
                    f"{unknown} cited source(s) have unknown retraction status.",
                )
            )
        return Outcome(
            citations=checked,
            output={"invalid_ids": list(reasons), "reasons": reasons},
            limitations=limitations,
        )

    @staticmethod
    def _reason(store: EvidenceStore, citation: Citation) -> tuple[str | None, bool]:
        """(why it is invalid or None, whether retraction status is unknown)."""
        chunk = store.chunk(citation.evidence_chunk_id)
        if chunk is None:
            return "CHUNK_UNKNOWN", False
        if chunk.evidence_source_id != citation.evidence_source_id:
            return "SOURCE_MISMATCH", False
        source = store.source(citation.evidence_source_id)
        if source is None:
            return "SOURCE_UNKNOWN", False
        if sha256_text(chunk.text) != chunk.text_sha256:
            return "HASH_MISMATCH", False
        quote = _squash(citation.quoted_text)
        # Whole words only, so a clipped number ("5" out of "50") cannot pass.
        pattern = rf"(?<![\w.]){re.escape(quote)}(?!\w|\.\d)"
        if not quote or not re.search(pattern, _squash(chunk.text)):
            return "QUOTE_NOT_VERBATIM", False
        if source.retracted is True:
            return "SOURCE_RETRACTED", False
        return None, source.retracted is None
