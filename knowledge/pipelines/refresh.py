"""Update pipeline: refresh stored sources, then flag existing results that cite retracted ones.

Refreshing and re-indexing happen in E08. The platform schedules run_update and supplies the
results it has stored; nothing here runs on its own.
"""

from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import EvidenceStore, Services
from vaidya_contracts import parse
from vaidya_contracts.models import ClinicalClaim, EngineRequest, EngineRunStatus, EvidenceSource

LIMITATION = {
    "code": "RETRACTED_SOURCE",
    "message": "A cited source was retracted. The claim needs verification again.",
}


class ResultStore(Protocol):
    """The platform's stored results: ClinicalClaim, ClinicalReport or EngineResult as JSON."""

    def records(self) -> Iterable[dict[str, Any]]: ...

    def flag(self, flag: "Flag") -> None:
        """Persist the flag. Must be idempotent: every run reports the same flags again."""
        ...


@dataclass(frozen=True)
class Flag:
    workspace_id: str
    record_id: str
    source_ids: tuple[str, ...]
    citation_ids: tuple[str, ...]
    chunk_ids: tuple[str, ...]
    # Set for claims only: the version to store. Reports and engine results are never edited.
    updated_claim: ClinicalClaim | None = None


@dataclass
class UpdateReport:
    checked: int = 0
    retractions: list[str] = field(default_factory=list)
    failures: dict[str, str] = field(default_factory=dict)  # source id -> error code
    flags: list[Flag] = field(default_factory=list)


def _latest(store: EvidenceStore) -> Iterator[EvidenceSource]:
    """The newest version of each publication that is not already known to be retracted."""
    groups: dict[tuple[str, str], list[EvidenceSource]] = {}
    for source in store.sources():
        groups.setdefault((source.source_system.value, source.external_id), []).append(source)
    for versions in groups.values():
        if not any(s.retracted is True for s in versions):
            yield max(versions, key=lambda s: s.retrieved_at)


def _walk(value: Any) -> Iterator[dict[str, Any]]:
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from _walk(child)


def flag_retracted(store: EvidenceStore, records: Iterable[dict[str, Any]]) -> list[Flag]:
    """One flag per stored record that cites, carries or depends on a retracted source."""
    retracted = {str(s.id) for s in store.sources() if s.retracted is True}
    if not retracted:
        return []
    chunk_source = {
        str(c.id): str(c.evidence_source_id)
        for c in store.chunks()
        if str(c.evidence_source_id) in retracted
    }
    items = list(records)
    flags: list[Flag] = []
    flagged_claims: set[tuple[str, str]] = set()
    # Claims first, so a report that only names a flagged claim is flagged too.
    for item in sorted(items, key=lambda r: "verification_status" not in r):
        workspace = str(item.get("workspace_id"))
        sources: set[str] = set()
        citations: set[str] = set()
        chunks: set[str] = set()
        depends = False
        for node in _walk(item):
            source = str(node.get("evidence_source_id"))
            chunk = str(node.get("evidence_chunk_id"))
            source = chunk_source.get(chunk, source)
            if source in retracted:
                sources.add(source)
                if "evidence_chunk_id" in node:
                    citations.add(str(node["id"]))
                    chunks.add(chunk)
                elif "text_sha256" in node:
                    chunks.add(str(node["id"]))
            named = [str(i) for i in node.get("claim_ids", [])]
            depends |= any((workspace, i) in flagged_claims for i in named)
        if not (sources or depends):
            continue
        updated = None
        if "verification_status" in item and "citations" in item:
            flagged_claims.add((workspace, str(item["id"])))
            updated = _reopen(item, citations)
        flags.append(
            Flag(
                workspace,
                str(item.get("id") or item.get("run_id")),
                tuple(sorted(sources)),
                tuple(sorted(citations)),
                tuple(sorted(chunks)),
                updated,
            )
        )
    return flags


def _reopen(claim: dict[str, Any], stale: set[str]) -> ClinicalClaim:
    """Back to UNVERIFIED with the citations invalidated. Never sets any other status."""
    notes: Sequence[dict[str, Any]] = claim["limitations"]
    return parse(
        ClinicalClaim,
        claim
        | {
            "citations": [
                c | {"integrity_status": "INVALID"} if str(c["id"]) in stale else c
                for c in claim["citations"]
            ],
            "verification_status": "UNVERIFIED",
            "verification_result_id": None,
            "limitations": [n for n in notes if n["code"] != LIMITATION["code"]] + [LIMITATION],
            "requires_review": True,
        },
    )


def run_update(
    services: Services,
    make_request: Callable[[UUID], EngineRequest],
    results: ResultStore,
) -> UpdateReport:
    """Refresh every live source, then flag. `make_request` builds an E08 refresh_source request.

    A source that cannot be checked is listed in failures; it is not treated as unretracted.
    """
    if services.evidence is None:
        raise ValueError("an evidence store is required")
    report = UpdateReport()
    for source in list(_latest(services.evidence)):
        result = run_engine(make_request(source.id), services)
        if result.status not in (EngineRunStatus.SUCCEEDED, EngineRunStatus.PARTIAL):
            report.failures[str(source.id)] = result.errors[0].code.value
            continue
        report.checked += 1
        if result.output and result.output["retraction_detected"]:
            report.retractions.append(str(source.id))
    # Always over every retracted source, so an interrupted earlier run is caught up.
    report.flags = flag_retracted(services.evidence, results.records())
    for item in report.flags:
        results.flag(item)
    return report
