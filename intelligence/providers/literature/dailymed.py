"""DailyMed SPL label index (web services v2). Metadata and link only: reuse terms are unverified.

Response shape and rate limit are unverified against the live service.
"""

import json
import re
from typing import Any

from intelligence.providers.literature.base import (
    Connector,
    ConnectorError,
    SourceRecord,
    partial_date,
)
from intelligence.providers.literature.text import sanitize

_SET_ID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")


class DailyMedConnector(Connector):
    source_system = "DAILYMED"
    base_url = "https://dailymed.nlm.nih.gov/dailymed/services/v2/"
    min_interval_s = 1.0  # limit unverified; stay conservative

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        return self._list({"drug_name": query, "pagesize": str(max_results)})[:max_results]

    def fetch(self, external_id: str) -> SourceRecord | None:
        if not _SET_ID.fullmatch(external_id):
            return None
        found = self._list({"setid": external_id})
        return next((r for r in found if r.external_id == external_id), None)

    def _list(self, params: dict[str, str]) -> list[SourceRecord]:
        body = self.get("spls.json", params)
        try:
            return [r for r in (_record(x) for x in json.loads(body)["data"]) if r]
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ConnectorError("DAILYMED returned an unreadable result") from exc


def _record(item: dict[str, Any]) -> SourceRecord | None:
    set_id, title = str(item.get("setid") or ""), sanitize(str(item.get("title") or ""))
    version = item.get("spl_version")
    if not (_SET_ID.fullmatch(set_id) and title) or version is None:
        return None  # a label without a version cannot be traced
    date = re.fullmatch(r"([A-Za-z]{3}) (\d{2}), (\d{4})", str(item.get("published_date") or ""))
    return SourceRecord(
        source_system="DAILYMED",
        external_id=set_id,
        title=title,
        url=f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={set_id}",
        published_at=partial_date(date[3], date[1], date[2]) if date else None,
        source_version=str(version),
    )
