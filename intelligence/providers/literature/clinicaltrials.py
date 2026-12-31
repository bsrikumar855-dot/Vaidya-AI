"""ClinicalTrials.gov REST API v2. Metadata only: some records carry third-party copyright.

A registered trial is not evidence of effect. The source version is the record's last update
date. Response shape and rate limit are unverified against the live service.
"""

import json
import re
from typing import Any

from intelligence.providers.literature.base import Connector, ConnectorError, SourceRecord
from intelligence.providers.literature.text import sanitize

_NCT = re.compile(r"NCT\d{8}")
_DATE = re.compile(r"\d{4}(-\d{2}(-\d{2})?)?")


class ClinicalTrialsConnector(Connector):
    source_system = "CLINICALTRIALS_GOV"
    base_url = "https://clinicaltrials.gov/api/v2/"
    min_interval_s = 1.2  # limit unverified; throttle conservatively

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        return self._studies({"query.term": query, "pageSize": str(max_results)})[:max_results]

    def fetch(self, external_id: str) -> SourceRecord | None:
        if not _NCT.fullmatch(external_id):
            return None
        found = self._studies({"filter.ids": external_id})
        return next((r for r in found if r.external_id == external_id), None)

    def _studies(self, params: dict[str, str]) -> list[SourceRecord]:
        body = self.get("studies", params | {"format": "json"})
        try:
            return [r for r in (_record(x) for x in json.loads(body)["studies"]) if r]
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ConnectorError("CLINICALTRIALS_GOV returned an unreadable result") from exc


def _date(module: dict[str, Any], key: str) -> str | None:
    value = str((module.get(key) or {}).get("date") or "")
    return value if _DATE.fullmatch(value) else None


def _record(study: dict[str, Any]) -> SourceRecord | None:
    protocol = study["protocolSection"]
    ident, status = protocol["identificationModule"], protocol.get("statusModule") or {}
    nct = str(ident.get("nctId") or "")
    title = sanitize(str(ident.get("briefTitle") or ""))
    updated = _date(status, "lastUpdatePostDateStruct")
    if not (_NCT.fullmatch(nct) and title and updated):
        return None
    return SourceRecord(
        source_system="CLINICALTRIALS_GOV",
        external_id=nct,
        title=title,
        url=f"https://clinicaltrials.gov/study/{nct}",
        published_at=_date(status, "studyFirstPostDateStruct"),
        source_version=updated,
    )
