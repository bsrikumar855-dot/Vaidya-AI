"""Reports what the platform can really do, read from the registries."""

import logging

import httpx
from pydantic import ValidationError

from app import __version__
from app.config.settings import Settings
from app.domain.modules import MODULES
from app.schemas.platform import Capabilities, Capability
from intelligence.registry import load_agents, load_engines
from vaidya_contracts import CONTRACT_VERSION, ContractError, parse
from vaidya_contracts.models import ImplementationStatus, ModelManifest, ModelManifestAvailability

logger = logging.getLogger(__name__)
DISCLAIMER = (
    "Vaidya AI is a research and educational platform. It is not a validated diagnostic system "
    "or an approved medical device."
)
_REASON = "Specified, not implemented. No medical functionality exists in this release."


async def _models(settings: Settings) -> list[Capability]:
    if not settings.model_service_url:
        return []
    try:
        async with httpx.AsyncClient(
            trust_env=False, timeout=settings.readiness_timeout_seconds
        ) as client:
            response = await client.get(settings.model_service_url.rstrip("/") + "/v1/models")
            response.raise_for_status()
            manifests = [parse(ModelManifest, m) for m in response.json()]
    except (httpx.HTTPError, ContractError, ValidationError, ValueError, TypeError) as exc:
        # The model_service readiness check reports the outage; no model is listed as available.
        logger.warning("model list unavailable", extra={"fields": {"error": type(exc).__name__}})
        return []
    return [
        Capability(
            id=m.model_id,
            name=m.family,
            kind="model",
            status=m.implementation_status,
            available=m.availability is ModelManifestAvailability.AVAILABLE,
            release=m.release.value,
            reason=f"Pending validation: {', '.join(m.pending_validation)}"
            if m.pending_validation
            else None,
        )
        for m in manifests
    ]


async def get_capabilities(settings: Settings) -> Capabilities:
    def describe(
        id_: str, name: str, kind: str, release: str, status: ImplementationStatus
    ) -> Capability:
        working = status is ImplementationStatus.WORKING
        return Capability.model_validate(
            {
                "id": id_,
                "name": name,
                "kind": kind,
                "release": release,
                "status": status,
                "available": working,
                "reason": None if working else _REASON,
            }
        )

    return Capabilities(
        service="vaidya-backend",
        version=__version__,
        environment=settings.app_env.value,
        disclaimer=DISCLAIMER,
        contract_version=CONTRACT_VERSION,
        capabilities=[
            *(describe(m.id, m.name, "module", m.release, m.status) for m in MODULES),
            *(describe(e.id, e.name, "engine", str(e.release), e.status) for e in load_engines()),
            *(describe(a.id, a.name, "agent", str(a.release), a.status) for a in load_agents()),
            *await _models(settings),
        ],
    )
