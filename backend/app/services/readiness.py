"""Dependency checks. Details expose the failure type only, never hosts or credentials."""

import asyncio
import logging
from collections.abc import Awaitable, Callable

import httpx
from redis.asyncio import Redis
from sqlalchemy import Engine

from app.config.settings import Settings
from app.database import check_database
from app.schemas.platform import DependencyCheck, Readiness
from app.services.object_storage import ObjectStorage

logger = logging.getLogger(__name__)
Probe = Callable[[], Awaitable[None]]


def _http_probe(url: str) -> Probe:
    async def probe() -> None:
        # trust_env=False: internal services must not be reached through a proxy.
        async with httpx.AsyncClient(trust_env=False) as client:
            response = await client.get(url)
            response.raise_for_status()

    return probe


def build_probes(settings: Settings, engine: Engine | None) -> list[tuple[str, bool, Probe | None]]:
    """(name, required, probe). A probe of None means the dependency is not configured."""

    def database_probe(target: Engine) -> Probe:
        async def probe() -> None:
            await asyncio.to_thread(check_database, target)

        return probe

    def redis_probe(url: str) -> Probe:
        async def probe() -> None:
            async with Redis.from_url(url) as client:
                await client.ping()

        return probe

    def http(base: str | None, path: str) -> Probe | None:
        return _http_probe(base.rstrip("/") + path) if base else None

    def signed_bucket_probe() -> None:
        storage = ObjectStorage(settings)
        try:
            storage.check()
        finally:
            storage.close()

    async def object_storage() -> None:
        await asyncio.to_thread(signed_bucket_probe)

    # Only what the current API needs is required. Promote the others when a feature uses them.
    return [
        ("postgresql", True, database_probe(engine) if engine is not None else None),
        (
            "redis",
            True,
            redis_probe(settings.redis_url.get_secret_value()) if settings.redis_url else None,
        ),
        ("qdrant", False, http(settings.qdrant_url, "/readyz")),
        (
            "object_storage",
            bool(settings.s3_endpoint_url),
            object_storage if settings.s3_endpoint_url else None,
        ),
        ("model_service", False, http(settings.model_service_url, "/health/live")),
    ]


async def _run(name: str, required: bool, probe: Probe | None, timeout: float) -> DependencyCheck:
    if probe is None:
        return DependencyCheck(name=name, status="not_configured", required=required)
    try:
        async with asyncio.timeout(timeout):
            await probe()
    except Exception as exc:
        logger.warning(
            "dependency check failed",
            extra={"fields": {"dependency": name, "error": type(exc).__name__}},
        )
        return DependencyCheck(
            name=name, status="failed", required=required, detail=type(exc).__name__
        )
    return DependencyCheck(name=name, status="ok", required=required)


async def check_readiness(settings: Settings, engine: Engine | None) -> Readiness:
    checks = await asyncio.gather(
        *(
            _run(name, required, probe, settings.readiness_timeout_seconds)
            for name, required, probe in build_probes(settings, engine)
        )
    )
    ready = all(c.status == "ok" for c in checks if c.required)
    return Readiness(status="ready" if ready else "not_ready", checks=list(checks))
