"""Literature connectors. Each refuses to run unless the source register enables its source."""

from typing import Any

from intelligence.providers.literature.base import (
    Connector,
    ConnectorDisabledError,
    ConnectorError,
    SourceRecord,
    registry_enabled,
)
from intelligence.providers.literature.europepmc import EuropePMCConnector
from intelligence.providers.literature.pubmed import PubMedConnector


def default_connectors(**options: Any) -> dict[str, Connector]:
    """The mapping to place in services.literature."""
    return {c.source_system: c(**options) for c in (PubMedConnector, EuropePMCConnector)}


__all__ = [
    "Connector",
    "ConnectorDisabledError",
    "ConnectorError",
    "EuropePMCConnector",
    "PubMedConnector",
    "SourceRecord",
    "default_connectors",
    "registry_enabled",
]
