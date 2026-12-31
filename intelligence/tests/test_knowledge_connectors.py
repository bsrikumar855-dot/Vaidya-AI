"""Connectors, register gate and rate limits. All responses are synthetic; no network is used.

Response shapes imitate the documented services and are unverified against them.
"""

import itertools
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx
import pytest
import yaml

from intelligence.contracts.build import now, provenance
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.knowledge_ingestion.sources import may_store_text
from intelligence.providers.literature import (
    ConnectorDisabledError,
    ConnectorError,
    all_connectors,
    base,
    registry_enabled,
    terms_verified,
)
from intelligence.providers.storage.memory import MemoryEvidenceStore
from vaidya_contracts import CONTRACT_VERSION
from vaidya_contracts.models import EngineRequest, EngineRunStatus, EvidenceSource

SET_ID = "11111111-2222-3333-4444-555555555555"
NEW = ("DAILYMED", "CLINICALTRIALS_GOV", "MEDLINEPLUS")


def article(number: str, licence: str, related: str = "") -> str:
    return f"""<?xml version="1.0"?>
<!DOCTYPE pmc-articleset PUBLIC "-//NLM//DTD Synthetic//EN" "x.dtd">
<pmc-articleset><article article-type="research-article"
 xmlns:xlink="http://www.w3.org/1999/xlink"><front><article-meta>
<article-id pub-id-type="pmc">{number}</article-id>
<title-group><article-title>Synthetic <italic>open</italic> article</article-title></title-group>
<pub-date><day>3</day><month>4</month><year>2022</year></pub-date>
<permissions>{licence}</permissions>{related}
<abstract><p>Invented abstract.</p></abstract></article-meta></front>
<body><sec><title>Methods</title><p>Invented full text.<fig><caption><p>Figure words.</p></caption></fig></p>
<table-wrap><p>Table words.</p></table-wrap></sec></body></article></pmc-articleset>"""


def licensed(url: str) -> str:
    return f'<license xlink:href="{url}"><license-p>Terms.</license-p></license>'


PMC = {
    "1": article("1", licensed("https://creativecommons.org/licenses/by-nc/4.0/")),
    "2": article("2", "<license><license-p>All rights reserved.</license-p></license>"),
    "3": article("3", licensed("https://example.org/our-own-terms")),
    "4": article(
        "4",
        licensed("https://creativecommons.org/publicdomain/zero/1.0/"),
        '<related-article related-article-type="retraction-forward"/>',
    ),
}
DAILYMED = {
    "data": [
        {
            "setid": SET_ID,
            "spl_version": 7,
            "title": "SYNTHOL tablet",
            "published_date": "Jan 05, 2026",
        },
        {"setid": SET_ID, "title": "No version, so not traceable"},
    ]
}
TRIALS = {
    "studies": [
        {
            "protocolSection": {
                "identificationModule": {"nctId": "NCT00000000", "briefTitle": "Invented trial"},
                "statusModule": {
                    "lastUpdatePostDateStruct": {"date": "2026-02-01"},
                    "studyFirstPostDateStruct": {"date": "2025-01"},
                },
            }
        }
    ]
}


def medline(summary: str = "Invented summary.") -> str:
    return f"""<nlmSearchResult><list>
<document url="https://medlineplus.gov/synthosis.html">
<content name="title">&lt;span class="qt0"&gt;Synthosis&lt;/span&gt;</content>
<content name="FullSummary">{summary}</content></document>
<document url="https://medlineplus.gov/ency/article/000000.htm"><content name="title">Encyclopedia</content></document>
<document url="https://evil.example/x.html"><content name="title">Elsewhere</content></document>
</list></nlmSearchResult>"""


def respond(seen: list[httpx.Request] | None = None, summary: str = "Invented summary.") -> Any:
    def handler(req: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(req)
        path, host = req.url.path, req.url.host
        if "esearch" in path:
            return httpx.Response(200, json={"esearchresult": {"idlist": list(PMC)}})
        if "efetch" in path:
            return httpx.Response(200, content=PMC[req.url.params["id"]].encode())
        if host == "dailymed.nlm.nih.gov":
            return httpx.Response(200, json=DAILYMED)
        if host == "clinicaltrials.gov":
            return httpx.Response(200, json=TRIALS)
        if host == "wsearch.nlm.nih.gov":
            return httpx.Response(200, text=medline(summary))
        return httpx.Response(404)

    return handler


def connectors(handler: Any = None, **options: Any) -> dict[str, Any]:
    return all_connectors(
        enabled=True,
        transport=httpx.MockTransport(handler or respond()),
        **({"sleep": lambda s: None} | options),
    )


def request(engine: str, operation: str, payload: dict[str, Any]) -> EngineRequest:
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
        payload=payload,
        timeout_ms=10_000,
        max_cost_usd=0,
        allow_external_providers=True,
    )


# --- register ----------------------------------------------------------------


def test_register_lists_ten_sources_all_disabled_with_provenance_fields() -> None:
    entries = yaml.safe_load(base.REGISTRY.read_text("utf-8"))["sources"]
    contract = EvidenceSource.model_fields["source_system"].annotation
    assert contract is not None
    assert {e["source_system"] for e in entries} == {m.value for m in contract}
    assert len(entries) == 10
    for e in entries:
        missing = {
            "access_method",
            "licensing",
            "allowed_content",
            "update_strategy",
            "provenance",
        } - set(e)
        assert not missing, (e["source_system"], missing)
        assert e["enabled"] is False, e["source_system"]
        assert e["verification"]["status"] != "VERIFIED"  # no terms page has been read in full


def test_every_connector_ships_disabled() -> None:
    made = all_connectors()
    assert set(NEW) | {"PUBMED", "PMC_OA", "EUROPE_PMC"} == set(made)
    for connector in made.values():
        assert not connector.enabled
        with pytest.raises(ConnectorDisabledError):
            connector.search("synthetic", 1)


def test_enabled_flag_alone_does_not_open_an_unverified_source(tmp_path: Path) -> None:
    path = tmp_path / "sources.yaml"

    def write(status: str, **extra: Any) -> None:
        entry = {"source_system": "PUBMED", "enabled": True, "verification": {"status": status}}
        path.write_text(yaml.safe_dump({"sources": [entry | extra]}), "utf-8")

    for status in ("PENDING", "SECONDARY", "OFFICIAL_SUMMARY"):
        write(status)
        assert not registry_enabled("PUBMED", path)
    write("VERIFIED")
    assert registry_enabled("PUBMED", path) and terms_verified("PUBMED", path)
    write("VERIFIED", blocked_by="licence needed")
    assert not registry_enabled("PUBMED", path)


def test_unverified_or_unknown_licence_blocks_passage_storage() -> None:
    assert not may_store_text("PMC_OA", None) and not may_store_text("PMC_OA", "proprietary")
    # Guideline publishers need verified terms too, whatever the record claims.
    assert not may_store_text("WHO", "CC BY-NC-SA 3.0 IGO")
    assert not may_store_text("NICE", "CC BY 4.0")


@pytest.mark.parametrize("system", ["WHO", "NICE"])
def test_no_guideline_passage_is_stored_and_no_guideline_connector_exists(system: str) -> None:
    services = Services(evidence=MemoryEvidenceStore())
    source = {
        "source_system": system,
        "external_id": "SYN-1",
        "title": "Synthetic guideline",
        "url": "https://example.org/g",
        "license": "CC BY-NC-SA 3.0 IGO",
        "source_version": "1",
    }
    result = run_engine(
        request("E08", "ingest_source", {"source": source, "text": "Invented recommendation."}),
        services,
    )
    assert result.status is EngineRunStatus.PARTIAL
    assert "METADATA_ONLY" in {x.code for x in result.limitations}
    assert services.evidence is not None and not services.evidence.chunks()
    assert system not in all_connectors()


# --- PMC ---------------------------------------------------------------------


def test_non_open_full_text_is_never_returned_or_stored() -> None:
    pmc = connectors()["PMC_OA"]
    found = {r.external_id: r for r in pmc.search("synthetic", 4)}
    assert found["PMC1"].license == "CC BY-NC 4.0"
    assert found["PMC1"].text == "Invented abstract.\n# Methods\nInvented full text."
    assert found["PMC1"].published_at == "2022-04-03"
    for closed in ("PMC2", "PMC3"):
        assert found[closed].license is None and found[closed].text is None
    assert found["PMC4"].license == "CC0" and found["PMC4"].retracted is True

    store = MemoryEvidenceStore()
    services = Services(evidence=store, literature={"PMC_OA": pmc})
    searched = run_engine(
        request(
            "E07",
            "search_sources",
            {"query": "synthetic", "data_classification": "SYNTHETIC"},
        ),
        services,
    )
    stored_from = {c.evidence_source_id for c in searched.evidence}
    assert searched.output is not None
    by_id = {s["id"]: s["external_id"] for s in searched.output["sources"]}
    assert {by_id[str(i)] for i in stored_from} == {"PMC1"}


def test_fetch_rejects_bad_ids_and_entity_declarations() -> None:
    assert connectors()["PMC_OA"].fetch("../1") is None
    hostile = b'<?xml version="1.0"?><!DOCTYPE a [<!ENTITY x "y">]><pmc-articleset/>'
    bad = connectors(lambda r: httpx.Response(200, content=hostile))["PMC_OA"]
    with pytest.raises(ConnectorError, match="entities"):
        bad.fetch("PMC1")


# --- labels, trials, patient references --------------------------------------


def test_new_connectors_return_versioned_metadata_without_text() -> None:
    made = connectors()
    label = made["DAILYMED"].search("synthol", 5)
    assert [(r.external_id, r.source_version, r.published_at) for r in label] == [
        (SET_ID, "7", "2026-01-05")
    ]
    trial = made["CLINICALTRIALS_GOV"].fetch("NCT00000000")
    assert trial is not None and trial.source_version == "2026-02-01"
    assert trial.published_at == "2025-01"
    topics = made["MEDLINEPLUS"].search("synthosis", 5)
    assert [(t.external_id, t.title) for t in topics] == [("synthosis", "Synthosis")]
    assert str(topics[0].source_version).startswith("content-sha256:")
    for record in [*label, trial, *topics]:
        assert record.text is None and record.license is None and record.retracted is None
    assert made["DAILYMED"].fetch("x") is None
    assert made["CLINICALTRIALS_GOV"].fetch("NCT1") is None


@pytest.mark.parametrize(
    ("system", "external_id"),
    [("DAILYMED", SET_ID), ("CLINICALTRIALS_GOV", "NCT00000000"), ("MEDLINEPLUS", "synthosis")],
)
def test_source_version_is_stored_per_document(system: str, external_id: str) -> None:
    store = MemoryEvidenceStore()
    services = Services(evidence=store, literature=connectors())
    fetched = run_engine(
        request("E07", "fetch_source", {"source_system": system, "external_id": external_id}),
        services,
    )
    assert fetched.output is not None
    source = fetched.output["sources"][0]
    assert source["source_version"]
    ingested = run_engine(request("E08", "ingest_source", {"source": source, "text": ""}), services)
    assert ingested.output is not None
    (saved,) = store.sources()
    assert saved.source_version == source["source_version"]


def test_refresh_stores_a_new_version_when_only_the_version_changes() -> None:
    store = MemoryEvidenceStore()
    services = Services(evidence=store, literature=connectors())
    first = services.literature["MEDLINEPLUS"].fetch("synthosis")
    source = {
        k: getattr(first, k)
        for k in ("source_system", "external_id", "title", "url", "source_version")
    }
    run_engine(request("E08", "ingest_source", {"source": source, "text": ""}), services)
    services.literature = connectors(respond(summary="A changed invented summary."))
    refresh = run_engine(
        request("E08", "refresh_source", {"source_id": str(store.sources()[0].id)}), services
    )
    assert refresh.output is not None and refresh.output["changed"] is True
    assert len({s.source_version for s in store.sources()}) == 2


@pytest.mark.parametrize("system", NEW)
def test_unreadable_response_is_an_explicit_error(system: str) -> None:
    broken = connectors(lambda r: httpx.Response(200, text="<html>maintenance</html>"))[system]
    with pytest.raises(ConnectorError):
        broken.search("synthetic", 1)


# --- limits and hosts --------------------------------------------------------


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.slept: list[float] = []

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    fake = Clock()
    monkeypatch.setattr(base.time, "monotonic", fake.monotonic)
    monkeypatch.setattr(base, "_NEXT", {})
    return fake


def test_interval_is_kept_between_requests_and_shared_per_host(clock: Clock) -> None:
    times: list[tuple[str, float]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        times.append((req.url.host, clock.now))
        if req.url.host == "clinicaltrials.gov":
            return httpx.Response(200, json=TRIALS)
        return httpx.Response(200, json={"esearchresult": {"idlist": []}})

    made = connectors(handler, sleep=clock.sleep)
    made["PUBMED"].search("a", 1)
    made["PMC_OA"].search("b", 1)  # another object, same NCBI host
    connectors(handler, sleep=clock.sleep)["PUBMED"].search("c", 1)
    stamps = [t for _, t in times]
    assert all(b - a >= 0.34 - 1e-9 for a, b in itertools.pairwise(stamps))
    made["CLINICALTRIALS_GOV"].search("d", 1)
    made["CLINICALTRIALS_GOV"].search("e", 1)
    assert times[-1][1] - times[-2][1] >= 1.2 - 1e-9


@pytest.mark.parametrize(("after", "attempts"), [("7", 3), ("3600", 1)])
def test_retry_after_is_respected(clock: Clock, after: str, attempts: int) -> None:
    times: list[float] = []

    def handler(req: httpx.Request) -> httpx.Response:
        times.append(clock.now)
        return httpx.Response(429, headers={"retry-after": after})

    with pytest.raises(ConnectorError, match="429"):
        connectors(handler, sleep=clock.sleep)["DAILYMED"].search("a", 1)
    assert len(times) == attempts
    assert all(b - a >= 7 for a, b in itertools.pairwise(times))


@pytest.mark.parametrize(
    "target",
    [
        "https://evil.example/steal",
        "http://dailymed.nlm.nih.gov/x",
        "https://dailymed.nlm.nih.gov:8443/x",
        "https://dailymed.nlm.nih.gov@evil.example/x",
    ],
)
def test_no_request_leaves_for_an_unapproved_host(target: str) -> None:
    seen: list[httpx.Request] = []
    connector = connectors(respond(seen))["DAILYMED"]
    with pytest.raises(ConnectorError, match="not approved"):
        connector.get(target, {})
    moved = connectors(respond(seen))["DAILYMED"]
    moved.base_url = "https://mirror.example/"
    with pytest.raises(ConnectorError, match="not approved"):
        moved.search("a", 1)
    assert seen == []


def test_redirects_are_not_followed() -> None:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(302, headers={"location": "https://evil.example/"})

    with pytest.raises(ConnectorError, match="302"):
        connectors(handler)["DAILYMED"].search("a", 1)
    assert {r.url.host for r in seen} == {"dailymed.nlm.nih.gov"}


def test_each_connector_uses_its_registered_host() -> None:
    for name, connector in all_connectors().items():
        assert connector._host == httpx.URL(connector.base_url).host, name
