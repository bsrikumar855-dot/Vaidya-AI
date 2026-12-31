"""Shared connector behaviour: registry gate, rate limit, timeout, size cap and retries."""

import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

USER_AGENT = "vaidya-ai-research"
MAX_BYTES = 5_000_000
REGISTRY = Path(__file__).parents[3] / "knowledge" / "source-registry" / "sources.yaml"
MAX_RETRY_AFTER_S = 60.0
# Upstream limits apply per host, not per connector object: PubMed and PMC share NCBI's.
_NEXT: dict[str, float] = {}
_LOCK = threading.Lock()
_MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]


class ConnectorError(RuntimeError):
    """The source could not be queried. Messages never contain the query."""


class ConnectorDisabledError(ConnectorError):
    """The source registry does not approve this connector."""


@dataclass(frozen=True)
class SourceRecord:
    source_system: str
    external_id: str
    title: str
    url: str
    published_at: str | None = None
    source_version: str | None = None
    license: str | None = None
    retracted: bool | None = None
    text: str | None = None
    publication_types: tuple[str, ...] = ()
    doi: str | None = None
    pmid: str | None = None
    pmcid: str | None = None


def registry_entry(source_system: str, path: Path = REGISTRY) -> dict[str, Any]:
    """The register entry, or {} when the register or the entry is absent."""
    if not path.is_file():
        return {}
    entries = yaml.safe_load(path.read_text(encoding="utf-8")).get("sources", [])
    return next((e for e in entries if e.get("source_system") == source_system), {})


def terms_verified(source_system: str, path: Path = REGISTRY) -> bool:
    """True only when the publisher's terms page was read in full and nothing blocks the source."""
    entry = registry_entry(source_system, path)
    status = (entry.get("verification") or {}).get("status")
    return status == "VERIFIED" and not entry.get("blocked_by")


def registry_enabled(source_system: str, path: Path = REGISTRY) -> bool:
    """Fail closed: enabled needs both the flag and verified terms."""
    enabled = registry_entry(source_system, path).get("enabled") is True
    return enabled and terms_verified(source_system, path)


def partial_date(year: str | None, month: str | None = None, day: str | None = None) -> str | None:
    """YYYY, YYYY-MM or YYYY-MM-DD; unreadable parts are dropped, never guessed."""
    if not year or not re.fullmatch(r"\d{4}", year):
        return None
    number = 0
    if month and month.isdigit():
        number = int(month)
    elif month and month[:3].lower() in _MONTHS:
        number = _MONTHS.index(month[:3].lower()) + 1
    if not 1 <= number <= 12:
        return year
    if day and day.isdigit() and 1 <= int(day) <= 31:
        return f"{year}-{number:02d}-{int(day):02d}"
    return f"{year}-{number:02d}"


class Connector:
    source_system: str
    base_url: str
    min_interval_s: float

    def __init__(
        self,
        *,
        enabled: bool | None = None,
        transport: Any = None,
        timeout_s: float = 20.0,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.enabled = registry_enabled(self.source_system) if enabled is None else enabled
        self._transport, self._timeout, self._sleep = transport, timeout_s, sleep
        self._host = str(registry_entry(self.source_system).get("api_host") or "")

    def _wait(self) -> None:
        """Hold this host's next slot; the lock makes concurrent callers queue."""
        with _LOCK:
            wait = _NEXT.get(self._host, 0.0) - time.monotonic()
            if wait > 0:
                self._sleep(wait)
            _NEXT[self._host] = time.monotonic() + self.min_interval_s

    def get(self, path: str, params: dict[str, str]) -> bytes:
        import httpx

        if not self.enabled:
            raise ConnectorDisabledError(f"{self.source_system} is not enabled in the register")
        with httpx.Client(
            base_url=self.base_url,
            timeout=self._timeout,
            transport=self._transport,
            headers={"User-Agent": USER_AGENT},
            follow_redirects=False,
        ) as client:
            url = client.build_request("GET", path, params=params).url
            if url.scheme != "https" or url.host != self._host or url.port is not None:
                raise ConnectorError(f"{self.source_system}: host is not approved in the register")
            failure = "no attempt"
            for attempt in range(3):
                self._wait()
                delay = float(2**attempt)
                try:
                    with client.stream("GET", url) as response:
                        status = response.status_code
                        if status == 200:
                            body = bytearray()
                            for block in response.iter_bytes():
                                body += block
                                if len(body) > MAX_BYTES:
                                    raise ConnectorError(f"{self.source_system} response too large")
                            return bytes(body)
                        failure = f"HTTP {status}"
                        if status != 429 and status < 500:
                            break
                        after = response.headers.get("retry-after", "")
                        if after.isdigit():
                            if int(after) > MAX_RETRY_AFTER_S:
                                break  # do not hammer a source that asked for a long pause
                            delay = max(delay, float(after))
                except httpx.HTTPError as exc:
                    failure = type(exc).__name__
                if attempt < 2:
                    self._sleep(delay)
        raise ConnectorError(f"{self.source_system} request failed: {failure}")

    def search(self, query: str, max_results: int) -> list[SourceRecord]:
        raise NotImplementedError

    def fetch(self, external_id: str) -> SourceRecord | None:
        raise NotImplementedError
