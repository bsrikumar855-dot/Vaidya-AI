"""Europe PMC REST search. The external id is "SOURCE:ID", for example "MED:123"."""

import json
import re
from typing import Any
from urllib.parse import quote

from intelligence.providers.literature.base import (
    Connector,
    ConnectorError,
    SourceRecord,
    partial_date,
)
from intelligence.providers.literature.text import sanitize


class EuropePMCConnector(Connector):
    source_system = "EUROPE_PMC"
    base_url = "https://www.ebi.ac.uk/europepmc/webservices/rest/"
    min_interval_s = 0.2  # official limit unconfirmed; stay well under the reported 10/s

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        body = self.get(
            "search",
            {"query": query, "format": "json", "resultType": "core", "pageSize": str(max_results)},
        )
        try:
            results = json.loads(body)["resultList"]["result"]
            return [r for r in (_record(x) for x in results[:max_results]) if r]
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ConnectorError("EUROPE_PMC returned an unreadable search result") from exc

    def fetch(self, external_id: str) -> SourceRecord | None:
        match = re.fullmatch(r"([A-Z]{3}):([A-Za-z0-9]{1,20})", external_id)
        if not match:
            return None
        found = self.search(f"EXT_ID:{match[2]} AND SRC:{match[1]}", 1)
        return found[0] if found and found[0].external_id == external_id else None


def _record(item: dict[str, Any]) -> SourceRecord | None:
    source, ident = str(item.get("source") or ""), str(item.get("id") or "")
    title = sanitize(str(item.get("title") or ""))
    if not (source and ident and title):
        return None
    types = tuple(str(t) for t in (item.get("pubTypeList") or {}).get("pubType", []))
    corrections = (item.get("commentCorrectionList") or {}).get("commentCorrection", [])
    retracted = any(t.lower() == "retracted publication" for t in types) or any(
        str(c.get("type", "")).lower() == "retraction in" for c in corrections
    )
    date = str(item.get("firstPublicationDate") or item.get("pubYear") or "").split("-")
    abstract = sanitize(str(item.get("abstractText") or ""))
    return SourceRecord(
        source_system="EUROPE_PMC",
        external_id=f"{source}:{ident}",
        title=title,
        url=f"https://europepmc.org/article/{quote(source)}/{quote(ident)}",
        published_at=partial_date(*date[:3]) if date[0] else None,
        license=str(item["license"]) if item.get("license") else None,
        retracted=True if retracted else None,  # absence is not proof: unknown stays null
        text=abstract or None,
        publication_types=types,
        doi=item.get("doi"),
        pmid=item.get("pmid"),
        pmcid=item.get("pmcid"),
    )
