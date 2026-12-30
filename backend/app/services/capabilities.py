"""Reports what the platform can really do, read from the registries."""

import logging

import httpx
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool

from app import __version__
from app.config.settings import Settings
from app.domain.modules import MODULES
from app.schemas.platform import Capabilities, Capability
from intelligence.contracts.base import BaseEngine
from intelligence.contracts.engine import NotImplementedEngine, build_engine
from intelligence.registry import load_agents, load_engines
from vaidya_contracts import CONTRACT_VERSION, ContractError, parse
from vaidya_contracts.models import ImplementationStatus, ModelManifest, ModelManifestAvailability

logger = logging.getLogger(__name__)
DISCLAIMER = (
    "Vaidya AI is a research and educational platform. It is not a validated diagnostic system "
    "or an approved medical device."
)
_EXECUTION_PENDING = "Platform execution is not enabled."


def _engine_reasons() -> dict[str, str]:
    # The API has no worker service bindings. This check does not execute engines or
    # import the workflow runtime. A missing optional engine dependency affects only that engine.
    reasons = {}
    for spec in load_engines():
        try:
            engine = build_engine(spec.id)
            if isinstance(engine, NotImplementedEngine):
                reasons[spec.id] = "No engine operations are implemented."
            elif isinstance(engine, BaseEngine):
                supported = engine.operations()
                ready = sum(
                    operation in supported and engine.check_operation(operation).ready
                    for operation in spec.operations
                )
                reasons[spec.id] = (
                    f"{ready} of {len(spec.operations)} operations ready with the API's current "
                    f"dependencies. {_EXECUTION_PENDING}"
                )
        except ImportError as exc:
            logger.debug(
                "engine readiness unavailable",
                extra={"fields": {"engine": spec.id, "error": type(exc).__name__}},
            )
    return reasons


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
    engine_reasons = await run_in_threadpool(_engine_reasons)

    def describe(
        id_: str, name: str, kind: str, release: str, status: ImplementationStatus
    ) -> Capability:
        available = kind == "module" and status is ImplementationStatus.WORKING
        reason = None
        if kind == "engine":
            reason = engine_reasons.get(
                id_, f"Engine readiness could not be determined. {_EXECUTION_PENDING}"
            )
        elif kind == "agent":
            reason = "Platform agent execution is not enabled."
        elif not available:
            reason = "This module is not available through the platform."
        return Capability.model_validate(
            {
                "id": id_,
                "name": name,
                "kind": kind,
                "release": release,
                "status": status,
                "available": available,
                "reason": reason,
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
