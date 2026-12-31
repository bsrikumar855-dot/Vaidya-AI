"""Literature connectors. Each refuses to run unless the source register enables its source."""

from typing import Any

from intelligence.providers.literature.base import (
    Connector,
    ConnectorDisabledError,
    ConnectorError,
    SourceRecord,
    registry_enabled,
    terms_verified,
)
from intelligence.providers.literature.clinicaltrials import ClinicalTrialsConnector
from intelligence.providers.literature.dailymed import DailyMedConnector
from intelligence.providers.literature.europepmc import EuropePMCConnector
from intelligence.providers.literature.medlineplus import MedlinePlusConnector
from intelligence.providers.literature.pmc import PMCConnector
from intelligence.providers.literature.pubmed import PubMedConnector


def default_connectors(**options: Any) -> dict[str, Connector]:
    """The mapping to place in services.literature."""
    return {c.source_system: c(**options) for c in (PubMedConnector, EuropePMCConnector)}


def all_connectors(**options: Any) -> dict[str, Connector]:
    """Every implemented connector. Each stays disabled until the register verifies its source."""
    others = (
        PMCConnector,
        DailyMedConnector,
        ClinicalTrialsConnector,
        MedlinePlusConnector,
    )
    return default_connectors(**options) | {c.source_system: c(**options) for c in others}


__all__ = [
    "ClinicalTrialsConnector",
    "Connector",
    "ConnectorDisabledError",
    "ConnectorError",
    "DailyMedConnector",
    "EuropePMCConnector",
    "MedlinePlusConnector",
    "PMCConnector",
    "PubMedConnector",
    "SourceRecord",
    "all_connectors",
    "default_connectors",
    "registry_enabled",
    "terms_verified",
]
