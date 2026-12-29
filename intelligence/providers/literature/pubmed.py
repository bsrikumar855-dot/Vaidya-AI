"""PubMed through NCBI E-utilities (esearch, efetch).

Abstracts have no per-record licence, so records carry license=None and ingestion keeps metadata only.
"""

import json
import re
import xml.etree.ElementTree as ET  # nosec B405 - types only; defusedxml parses
from typing import Any

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

from intelligence.providers.literature.base import (
    Connector,
    ConnectorError,
    SourceRecord,
    partial_date,
)
from intelligence.providers.literature.text import sanitize


class PubMedConnector(Connector):
    source_system = "PUBMED"
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    min_interval_s = 0.34  # 3 requests/s without a key (registry: pending confirmation)

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        body = self.get(
            "esearch.fcgi",
            {
                "db": "pubmed",
                "term": query,
                "retmax": str(max_results),
                "retmode": "json",
                "tool": "vaidya-ai-research",
            },
        )
        try:
            ids = [str(i) for i in json.loads(body)["esearchresult"]["idlist"]]
        except (ValueError, KeyError, TypeError) as exc:
            raise ConnectorError("PUBMED returned an unreadable search result") from exc
        return self._records(ids[:max_results])

    def fetch(self, external_id: str) -> SourceRecord | None:
        if not re.fullmatch(r"\d{1,9}", external_id):
            return None
        return next(iter(self._records([external_id])), None)

    def _records(self, ids: list[str]) -> list[SourceRecord]:
        if not ids:
            return []
        body = self.get(
            "efetch.fcgi",
            {"db": "pubmed", "id": ",".join(ids), "retmode": "xml", "tool": "vaidya-ai-research"},
        )
        if b"<!ENTITY" in body:
            raise ConnectorError("PUBMED response declares XML entities; rejected")
        try:
            root = fromstring(body)
        except (ET.ParseError, DefusedXmlException) as exc:
            raise ConnectorError("PUBMED returned unreadable XML") from exc
        return [r for r in (_record(a) for a in root.findall("PubmedArticle")) if r]


def _text(node: Any) -> str:
    return "" if node is None else sanitize("".join(node.itertext()))


def _record(article: Any) -> SourceRecord | None:
    pmid = _text(article.find("MedlineCitation/PMID"))
    title = _text(article.find(".//ArticleTitle"))
    if not pmid.isdigit() or not title:
        return None
    types = tuple(_text(t) for t in article.findall(".//PublicationType"))
    retracted = "Retracted Publication" in types or any(
        c.get("RefType") == "RetractionIn" for c in article.findall(".//CommentsCorrections")
    )
    parts = []
    for node in article.findall(".//Abstract/AbstractText"):
        label, body = node.get("Label"), _text(node)
        if body:
            parts.append(f"{sanitize(label)}: {body}" if label else body)
    ids = {i.get("IdType"): _text(i) for i in article.findall("PubmedData/ArticleIdList/ArticleId")}
    date = article.find(".//JournalIssue/PubDate")
    published = None
    if date is not None:
        published = partial_date(
            date.findtext("Year"), date.findtext("Month"), date.findtext("Day")
        )
    return SourceRecord(
        source_system="PUBMED",
        external_id=pmid,
        title=title,
        url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
        published_at=published,
        retracted=retracted,
        text="\n".join(parts) or None,
        publication_types=types,
        doi=ids.get("doi") or None,
        pmid=pmid,
        pmcid=ids.get("pmc") or None,
    )
