"""PMC open-access articles through E-utilities (db=pmc), JATS XML.

Full text is kept only when the article carries one machine-readable Creative Commons licence.
Anything else is returned as metadata. Retraction status is true or unknown, never false.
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

_CC = re.compile(
    r"https?://creativecommons\.org/(?:licenses/(by(?:-nc)?(?:-nd|-sa)?)/(\d\.\d)(/igo)?"
    r"|(publicdomain/zero)/1\.0)(?:/(?:legalcode)?)?"
)
_XLINK = "{http://www.w3.org/1999/xlink}href"
# Figures, tables and supplements often carry third-party rights of their own.
_SKIP = {"fig", "fig-group", "table-wrap", "supplementary-material", "boxed-text", "disp-quote"}


class PMCConnector(Connector):
    source_system = "PMC_OA"
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    min_interval_s = 0.34  # shared NCBI host limit (register: pending confirmation)

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        body = self.get(
            "esearch.fcgi",
            {
                "db": "pmc",
                "term": f"({query}) AND open access[filter]",
                "retmax": str(max_results),
                "retmode": "json",
                "tool": "vaidya-ai-research",
            },
        )
        try:
            ids = [str(i) for i in json.loads(body)["esearchresult"]["idlist"]]
        except (ValueError, KeyError, TypeError) as exc:
            raise ConnectorError("PMC_OA returned an unreadable search result") from exc
        found = (self.fetch(f"PMC{i}") for i in ids[:max_results])
        return [r for r in found if r]

    def fetch(self, external_id: str) -> SourceRecord | None:
        if not re.fullmatch(r"PMC\d{1,9}", external_id):
            return None
        body = self.get(
            "efetch.fcgi",
            {"db": "pmc", "id": external_id[3:], "retmode": "xml", "tool": "vaidya-ai-research"},
        )
        if b"<!ENTITY" in body:
            raise ConnectorError("PMC_OA response declares XML entities; rejected")
        try:
            root = fromstring(body)
        except (ET.ParseError, DefusedXmlException) as exc:
            raise ConnectorError("PMC_OA returned unreadable XML") from exc
        article = root if root.tag == "article" else root.find("article")
        record = None if article is None else _record(article)
        return record if record and record.external_id == external_id else None


def _licence(meta: Any) -> str | None:
    """One recognised licence, or None. Conflicting or free-text terms are not interpreted."""
    nodes = meta.findall("permissions/license")
    if len(nodes) != 1:
        return None
    links = [nodes[0].get(_XLINK) or ""]
    links += [(n.text or "").strip() for n in nodes[0].iter() if n.tag.endswith("license_ref")]
    found = set()
    for link in filter(None, links):
        match = _CC.fullmatch(link)
        if not match:
            return None
        found.add(
            "CC0" if match[4] else f"CC {match[1].upper()} {match[2]}{' IGO' if match[3] else ''}"
        )
    return found.pop() if len(found) == 1 else None


def _inline(node: Any) -> str:
    parts = [node.text or ""]
    for child in node:
        if child.tag not in _SKIP and child.find("permissions") is None:
            parts.append(_inline(child))
        parts.append(child.tail or "")
    return "".join(parts)


def _blocks(node: Any) -> list[str]:
    out: list[str] = []
    for child in node:
        if child.tag in _SKIP or child.find("permissions") is not None:
            continue
        if child.tag == "p":
            out.append(" ".join(_inline(child).split()))
        elif child.tag == "title":
            out.append("# " + " ".join(_inline(child).split()))
        else:
            out += _blocks(child)
    return out


def _record(article: Any) -> SourceRecord | None:
    meta = article.find("front/article-meta")
    if meta is None:
        return None
    ids = {i.get("pub-id-type"): (i.text or "").strip() for i in meta.findall("article-id")}
    number = (ids.get("pmc") or ids.get("pmcid") or "").removeprefix("PMC")
    node = meta.find("title-group/article-title")
    title = "" if node is None else sanitize(_inline(node))
    if not number.isdigit() or not title:
        return None
    licence = _licence(meta)
    text = None
    if licence:
        sections = [meta.find("abstract"), article.find("body")]
        text = sanitize("\n".join(b for s in sections if s is not None for b in _blocks(s))) or None
    retracted = any(
        r.get("related-article-type") == "retraction-forward"
        for r in meta.findall("related-article")
    )
    date = meta.find("pub-date")
    published = None
    if date is not None:
        published = partial_date(
            date.findtext("year"), date.findtext("month"), date.findtext("day")
        )
    kind = article.get("article-type")
    version = meta.findtext("article-version")
    return SourceRecord(
        source_system="PMC_OA",
        external_id=f"PMC{number}",
        title=title,
        url=f"https://pmc.ncbi.nlm.nih.gov/articles/PMC{number}/",
        published_at=published,
        source_version=version.strip() if version else None,
        license=licence,
        retracted=True if retracted else None,
        text=text,
        publication_types=(kind,) if kind else (),
        doi=ids.get("doi") or None,
        pmid=ids.get("pmid") or None,
        pmcid=f"PMC{number}",
    )
