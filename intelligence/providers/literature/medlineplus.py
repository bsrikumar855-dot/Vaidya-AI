"""MedlinePlus health topic web service. Metadata and link only: reuse terms are unverified.

The service gives no version number, so the source version is a digest of the returned summary.
Response shape and rate limit are unverified against the live service.
"""

import hashlib
import re
import xml.etree.ElementTree as ET  # nosec B405 - types only; defusedxml parses
from typing import Any

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

from intelligence.providers.literature.base import Connector, ConnectorError, SourceRecord
from intelligence.providers.literature.text import sanitize

# Health topic pages only: the encyclopedia (/ency/) and drug monographs (/druginfo/) are excluded.
_TOPIC = re.compile(r"https://medlineplus\.gov/([a-z0-9]{1,80})\.html")


class MedlinePlusConnector(Connector):
    source_system = "MEDLINEPLUS"
    base_url = "https://wsearch.nlm.nih.gov/ws/"
    min_interval_s = 1.0  # limit unverified; stay conservative

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        body = self.get("query", {"db": "healthTopics", "term": query, "retmax": str(max_results)})
        if b"<!ENTITY" in body:
            raise ConnectorError("MEDLINEPLUS response declares XML entities; rejected")
        try:
            root = fromstring(body)
        except (ET.ParseError, DefusedXmlException) as exc:
            raise ConnectorError("MEDLINEPLUS returned unreadable XML") from exc
        if root.tag != "nlmSearchResult":
            raise ConnectorError("MEDLINEPLUS returned an unexpected document")
        found = (_record(d) for d in root.findall("list/document"))
        return [r for r in found if r][:max_results]

    def fetch(self, external_id: str) -> SourceRecord | None:
        """The service has no lookup by id: search for the topic slug and match it exactly."""
        if not re.fullmatch(r"[a-z0-9]{1,80}", external_id):
            return None
        return next((r for r in self.search(external_id, 10) if r.external_id == external_id), None)


def _record(document: Any) -> SourceRecord | None:
    url = str(document.get("url") or "")
    match = _TOPIC.fullmatch(url)
    fields = {c.get("name"): "".join(c.itertext()) for c in document.findall("content")}
    title = sanitize(fields.get("title") or "")
    if not (match and title):
        return None
    summary = sanitize(fields.get("FullSummary") or "")
    digest = hashlib.sha256(f"{title}\n{summary}".encode()).hexdigest()[:16]
    return SourceRecord(
        source_system="MEDLINEPLUS",
        external_id=match[1],
        title=title,
        url=url,
        source_version=f"content-sha256:{digest}",
    )
