"""E07 Medical Research: query approved connectors and return source records with provenance."""

import re
from dataclasses import asdict
from typing import Any

from intelligence.contracts.base import (
    BaseEngine,
    EngineFailure,
    Operation,
    Outcome,
    abstain,
    unavailable,
)
from intelligence.contracts.build import dump, limitation
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.engines.knowledge_ingestion.sources import (
    build_chunks,
    build_source,
    may_store_text,
    quality_tier,
)
from intelligence.providers.literature import ConnectorDisabledError, ConnectorError, SourceRecord
from intelligence.providers.literature.text import sanitize
from vaidya_contracts.models import EngineRequest, ErrorCode

# A coarse last guard, not de-identification (E02 does that).
_IDENTIFIER = re.compile(
    r"[\w.+-]+@[\w-]+\.\w+|\b\d{3}[- .]\d{3}[- .]\d{4}\b|\b\d{9,}\b|(?i:\b(mrn|uhid|aadhaar)\b)"
)


class ResearchEngine(BaseEngine):
    engine_id = "E07"

    def operations(self) -> dict[str, Operation]:
        return {"search_sources": self._search, "fetch_source": self._fetch}

    def check_readiness(self) -> Readiness:
        if not self.services.literature:
            return Readiness(ready=False, reasons=("E07 has no literature connector",))
        return Readiness(ready=True)

    def _guard(self, request: EngineRequest) -> None:
        if not self.services.literature:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No connector is configured.")
        if not request.allow_external_providers:
            raise unavailable(
                ErrorCode.FORBIDDEN,
                "Literature search sends the query outside; the request does not allow that.",
            )

    def _search(self, request: EngineRequest) -> Outcome:
        query = request.payload.get("query")
        limit = request.payload.get("max_results", 10)
        sources = request.payload.get("sources") or sorted(self.services.literature)
        if not isinstance(query, str) or not query.strip() or len(query) > 1000:
            raise InputValidationError("query must be 1 to 1000 characters")
        if _IDENTIFIER.search(query):
            raise InputValidationError("query looks like it contains a personal identifier")
        if type(limit) is not int or not 1 <= limit <= 50:
            raise InputValidationError("max_results must be an integer from 1 to 50")
        if not isinstance(sources, list) or not all(isinstance(s, str) for s in sources):
            raise InputValidationError("sources must be a list of source systems")
        self._guard(request)
        if request.payload.get("data_classification") not in ("SYNTHETIC", "DEIDENTIFIED"):
            raise unavailable(
                ErrorCode.FORBIDDEN,
                "Only SYNTHETIC or DEIDENTIFIED text may be sent to a literature service.",
            )

        records: list[SourceRecord] = []
        failures: list[tuple[str, str]] = []
        answered = disabled = 0
        for name in dict.fromkeys(sources):
            connector = self.services.literature.get(name)
            if connector is None:
                failures.append((name, "no connector is configured"))
                continue
            try:
                records += connector.search(query.strip(), limit)
                answered += 1
            except ConnectorDisabledError as exc:
                disabled += 1
                failures.append((name, str(exc)))
            except ConnectorError as exc:
                failures.append((name, str(exc)))
        if not answered:
            reasons = "; ".join(f"{n}: {r}" for n, r in failures)
            if disabled == len(failures):
                raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, reasons)
            raise EngineFailure(ErrorCode.PROVIDER_ERROR, reasons, retryable=True)

        out = self._outcome(request, _dedupe(records))
        for name, reason in failures:
            out.partial = True
            out.limitations.append(
                limitation("SOURCE_UNAVAILABLE", f"{name} was not searched: {reason}")
            )
            out.errors.append((ErrorCode.PROVIDER_ERROR, f"{name}: {reason}"))
        if not records and not failures:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "The searched sources returned no records.")
        return out

    def _fetch(self, request: EngineRequest) -> Outcome:
        name, ident = request.payload.get("source_system"), request.payload.get("external_id")
        if not isinstance(name, str) or not isinstance(ident, str) or not ident:
            raise InputValidationError("payload needs source_system and external_id")
        self._guard(request)
        connector = self.services.literature.get(name)
        if connector is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, f"No connector for {name}.")
        try:
            found = connector.fetch(ident)
        except ConnectorDisabledError as exc:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, str(exc)) from exc
        except ConnectorError as exc:
            raise EngineFailure(ErrorCode.PROVIDER_ERROR, str(exc), retryable=True) from exc
        if found is None:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "The identifier did not resolve.")
        return self._outcome(request, [found])

    def _outcome(self, request: EngineRequest, records: list[SourceRecord]) -> Outcome:
        """Passages only for openly licensed, non-retracted records; otherwise metadata."""
        out = Outcome()
        sources: list[dict[str, Any]] = []
        withheld = retracted = unknown = 0
        for item in records:
            text = sanitize(item.text or "")
            permitted = may_store_text(item.source_system, item.license)
            source = build_source(
                request, self.engine_id, self.version, asdict(item), text if permitted else ""
            )
            sources.append(dump(source))
            unknown += item.retracted is None
            if item.retracted:
                retracted += 1
            elif text and not permitted:
                withheld += 1
            elif text:
                types = list(item.publication_types)
                out.evidence += build_chunks(
                    request,
                    self.engine_id,
                    self.version,
                    source,
                    text,
                    quality_tier(types, item.source_system),
                    types,
                )
        for count, code, message in (
            (withheld, "METADATA_ONLY", "record(s) have no open licence; text withheld."),
            (retracted, "RETRACTED_SOURCE", "record(s) are retracted and give no evidence."),
            (unknown, "RETRACTION_UNKNOWN", "record(s) have unknown retraction status."),
        ):
            if count:
                out.limitations.append(limitation(code, f"{count} {message}"))
        out.output = {"sources": sources}
        return out


def _dedupe(records: list[SourceRecord]) -> list[SourceRecord]:
    """Drop repeats by DOI, PMID or PMCID; a retracted copy wins over an unflagged one."""
    seen: set[str] = set()
    kept = []
    for item in sorted(records, key=lambda r: r.retracted is not True):
        keys = {f"{item.source_system}:{item.external_id}"}
        keys |= {f"doi:{item.doi.lower()}"} if item.doi else set()
        keys |= {f"pmid:{item.pmid}"} if item.pmid else set()
        keys |= {f"pmcid:{item.pmcid}"} if item.pmcid else set()
        if not keys & seen:
            kept.append(item)
        seen |= keys
    return kept
