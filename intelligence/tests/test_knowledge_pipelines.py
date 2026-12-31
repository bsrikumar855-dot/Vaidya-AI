"""Terminology lookup and the retraction pipeline. Every table and record here is synthetic."""

import subprocess
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import httpx
import pytest

from intelligence.contracts.build import dump, now, provenance, record
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.providers.literature import default_connectors
from intelligence.providers.storage.memory import MemoryEvidenceStore
from intelligence.providers.storage.vectors import MemoryVectorIndex
from knowledge.pipelines.refresh import Flag, flag_retracted, run_update
from knowledge.pipelines.terminology import LoincTable, TerminologyError, UcumTable
from vaidya_contracts import CONTRACT_VERSION, validate
from vaidya_contracts.models import Citation, ClinicalClaim, EngineRequest

ROOT = Path(__file__).parents[2]

UCUM = """<?xml version="1.0"?>
<root xmlns="http://unitsofmeasure.org/ucum-essence" version="0.0-synthetic">
<prefix Code="m"><name>milli</name></prefix><prefix Code="d"><name>deci</name></prefix>
<base-unit Code="m"><name>meter</name></base-unit>
<unit Code="g" isMetric="yes"><name>gram</name></unit>
<unit Code="L" isMetric="yes"><name>liter</name></unit>
<unit Code="mol" isMetric="yes"><name>mole</name></unit>
<unit Code="10*" isMetric="no"><name>ten</name></unit>
<unit Code="[in_i]" isMetric="no"><name>inch</name></unit>
</root>"""

HEADER = "LOINC_NUM,LONG_COMMON_NAME,COMPONENT,PROPERTY,TIME_ASPCT,SYSTEM,SCALE_TYP,METHOD_TYP,STATUS,EXAMPLE_UCUM_UNITS"
# Invented codes and names: no LOINC content.
ROW = '00000-0,"Invented analyte, synthetic",Invented,MCnc,Pt,Bld,Qn,,DEPRECATED,mg/dL'


def test_ucum_lookup_records_the_release(tmp_path: Path) -> None:
    path = tmp_path / "essence.xml"
    path.write_text(UCUM, "utf-8")
    table = UcumTable(path)
    for code in (
        "m",
        "mg",
        "mg/dL",
        "mmol/L",
        "10*3/mL",
        "g.m2",
        "/m",
        "mg{creat}",
        "{cells}/L",
        "[in_i]",
    ):
        unit = table.lookup(code)
        assert unit is not None, code
        assert unit.release.version == "0.0-synthetic" and len(unit.release.sha256) == 64
    for code in ("MG", "mg/dl", "k[in_i]", "m[in_i]", "xyz", "", "mg/(dL)", "m g"):
        assert table.lookup(code) is None, code


def test_ucum_file_without_version_or_with_entities_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "essence.xml"
    path.write_text(UCUM.replace(' version="0.0-synthetic"', ""), "utf-8")
    with pytest.raises(TerminologyError, match="version"):
        UcumTable(path)
    path.write_text('<!DOCTYPE r [<!ENTITY a "b">]><root version="1"/>', "utf-8")
    with pytest.raises(TerminologyError, match="entities"):
        UcumTable(path)
    with pytest.raises(TerminologyError, match="not found"):
        UcumTable(tmp_path / "absent.xml")


def test_loinc_lookup_records_the_supplied_version(tmp_path: Path) -> None:
    path = tmp_path / "table.csv"
    path.write_text(f"{HEADER}\n{ROW}\n", "utf-8")
    term = LoincTable(path, version="synthetic-1").lookup("00000-0")
    assert term is not None and term.status == "DEPRECATED"
    assert term.long_common_name == "Invented analyte, synthetic"
    assert term.release.version == "synthetic-1" and term.release.system == "LOINC"
    assert LoincTable(path, version="synthetic-1").lookup("1-1") is None
    with pytest.raises(TerminologyError, match="version"):
        LoincTable(path, version=" ")
    path.write_text("LOINC_NUM\n00000-0\n", "utf-8")
    with pytest.raises(TerminologyError, match="columns"):
        LoincTable(path, version="1")
    path.write_text(f"{HEADER}\n{ROW}\n{ROW}\n", "utf-8")
    with pytest.raises(TerminologyError, match="repeats"):
        LoincTable(path, version="1")


def test_no_loinc_or_ucum_release_file_is_committed() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],  # noqa: S607
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.splitlines()
    data = (".csv", ".tsv", ".txt", ".zip", ".xlsx", ".xml")
    offenders = [
        f
        for f in listed
        if f.lower().endswith(data)
        and (
            "loinc" in f.lower()
            or "ucum" in f.lower()
            or b"LOINC_NUM" in (ROOT / f).read_bytes()[:4000]
        )
    ]
    assert offenders == []


# --- retraction --------------------------------------------------------------


def request(operation: str, payload: dict[str, Any]) -> EngineRequest:
    return EngineRequest(
        schema_version=CONTRACT_VERSION,
        id=uuid4(),
        workspace_id=uuid4(),
        case_id=None,
        correlation_id=uuid4(),
        execution_id=None,
        created_at=now(),
        provenance=provenance("test", "1"),
        engine_id="E08",
        operation=operation,
        artifact_ids=[],
        payload=payload,
        timeout_ms=10_000,
        max_cost_usd=0,
        allow_external_providers=True,
    )


class Embedder:
    name, external = "fake", False

    def embed(self, texts: Any, *, query: bool = False) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]


class Results:
    def __init__(self, records: list[dict[str, Any]]) -> None:
        self.stored = records
        self.flags: dict[str, Flag] = {}

    def records(self) -> Iterable[dict[str, Any]]:
        return self.stored

    def flag(self, flag: Flag) -> None:
        self.flags[flag.record_id] = flag


def pubmed_xml(pmid: str, retracted: bool) -> bytes:
    kind = "Retracted Publication" if retracted else "Journal Article"
    return f"""<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>{pmid}</PMID><Article>
<ArticleTitle>Synthetic {pmid}</ArticleTitle><PublicationTypeList><PublicationType>{kind}
</PublicationType></PublicationTypeList></Article></MedlineCitation></PubmedArticle>
</PubmedArticleSet>""".replace(f"{kind}\n", kind).encode()


def setup() -> tuple[Services, list[str]]:
    services = Services(
        evidence=MemoryEvidenceStore(), embedder=Embedder(), vector_index=MemoryVectorIndex()
    )
    for pmid in ("111", "222"):
        source = {
            "source_system": "PUBMED",
            "external_id": pmid,
            "title": f"Synthetic {pmid}",
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            "license": "CC BY 4.0",
            "retracted": False,
        }
        run_engine(
            request("ingest_source", {"source": source, "text": f"Invented passage {pmid}."}),
            services,
        )
    events: list[str] = []
    services.emit = lambda event, data: events.append(event)

    def handler(req: httpx.Request) -> httpx.Response:
        pmid = req.url.params["id"]
        return httpx.Response(200, content=pubmed_xml(pmid, retracted=pmid == "111"))

    services.literature = default_connectors(
        enabled=True, transport=httpx.MockTransport(handler), sleep=lambda s: None
    )
    return services, events


def stored_claim(services: Services, pmid: str) -> dict[str, Any]:
    store = services.evidence
    assert store is not None
    source = next(s for s in store.sources() if s.external_id == pmid)
    chunk = next(c for c in store.chunks() if c.evidence_source_id == source.id)
    base = request("ingest_source", {})
    citation = record(
        Citation,
        base,
        "t",
        "1",
        evidence_source_id=str(source.id),
        evidence_chunk_id=str(chunk.id),
        quoted_text=chunk.text,
        integrity_status="VALID",
        stance="SUPPORTS",
    )
    claim = record(
        ClinicalClaim,
        base,
        "t",
        "1",
        text=f"Invented claim {pmid}.",
        origin="GENERATED",
        parent_claim_id=None,
        citations=[dump(citation)],
        observation_ids=[],
        verification_status="SUPPORTED",
        verification_result_id=str(uuid4()),
        execution_mode="LIVE",
        limitations=[],
        requires_review=True,
    )
    return dump(claim)


def test_retraction_reaches_existing_claims_reports_and_results() -> None:
    services, events = setup()
    store = services.evidence
    assert store is not None
    hit, clean = stored_claim(services, "111"), stored_claim(services, "222")
    # A report that names the claim only, and an engine result carrying the passage.
    report = {
        "id": str(uuid4()),
        "workspace_id": hit["workspace_id"],
        "sections": [{"claim_ids": [hit["id"]], "citations": []}],
    }
    chunk = next(c for c in store.chunks() if c.text.endswith("111."))
    result = {
        "run_id": str(uuid4()),
        "workspace_id": hit["workspace_id"],
        "evidence": [dump(chunk)],
    }
    other_workspace = report | {"id": str(uuid4()), "workspace_id": str(uuid4())}
    results = Results([report, clean, hit, result, other_workspace])
    assert flag_retracted(store, results.records()) == []

    hashes = {c.id: c.text_sha256 for c in store.chunks()}
    update = run_update(
        services, lambda i: request("refresh_source", {"source_id": str(i)}), results
    )
    assert update.checked == 2 and len(update.retractions) == 1 and not update.failures
    assert events == ["knowledge.retraction_detected"]
    assert set(results.flags) == {hit["id"], report["id"], result["run_id"]}
    updated = results.flags[hit["id"]].updated_claim
    assert updated is not None
    validate("ClinicalClaim", dump(updated))
    assert updated.verification_status.value == "UNVERIFIED" and updated.requires_review
    assert [c.integrity_status.value for c in updated.citations] == ["INVALID"]
    assert "RETRACTED_SOURCE" in {x.code for x in updated.limitations}
    assert results.flags[report["id"]].updated_claim is None
    assert hit["verification_status"] == "SUPPORTED"  # inputs are not mutated
    assert services.vector_index.missing("fake", hashes) == {chunk.id}

    # A later run finds the same flags again without stacking limitations.
    results.stored = [dump(updated)]
    again = run_update(
        services, lambda i: request("refresh_source", {"source_id": str(i)}), results
    )
    assert again.checked == 1 and not again.retractions
    repeat = again.flags[0].updated_claim
    assert repeat is not None and len(repeat.limitations) == 1


def test_a_source_that_cannot_be_checked_is_reported_as_a_failure() -> None:
    services, _ = setup()
    services.literature = default_connectors(
        enabled=True,
        transport=httpx.MockTransport(lambda r: httpx.Response(503)),
        sleep=lambda s: None,
    )
    update = run_update(
        services, lambda i: request("refresh_source", {"source_id": str(i)}), Results([])
    )
    assert update.checked == 0 and set(update.failures.values()) == {"PROVIDER_ERROR"}
    assert {UUID(i) for i in update.failures} == {s.id for s in services.evidence.sources()}  # type: ignore[union-attr]
