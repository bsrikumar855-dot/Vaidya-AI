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

logger = logging.getLogger(__name__)
Probe = Callable[[], Awaitable[None]]


def _http_probe(url: str, *, any_status: bool = False) -> Probe:
    async def probe() -> None:
        # trust_env=False: internal services must not be reached through a proxy.
        async with httpx.AsyncClient(trust_env=False) as client:
            response = await client.get(url)
            if not any_status:
                response.raise_for_status()

    return probe


def build_probes(settings: Settings, engine: Engine | None) -> list[tuple[str, bool, Probe | None]]:
    """(name, required, probe). A probe of None means the dependency is not configured."""

    async def database() -> None:
        assert engine is not None  # noqa: S101 - narrowed by the caller below
        await asyncio.to_thread(check_database, engine)

    async def redis() -> None:
        assert settings.redis_url is not None  # noqa: S101
        async with Redis.from_url(settings.redis_url.get_secret_value()) as client:
            await client.ping()

    def http(base: str | None, path: str, *, any_status: bool = False) -> Probe | None:
        return _http_probe(base.rstrip("/") + path, any_status=any_status) if base else None

    # Only what the current API needs is required. Promote the others when a feature uses them.
    return [
        ("postgresql", True, database if engine else None),
        ("redis", True, redis if settings.redis_url else None),
        ("qdrant", False, http(settings.qdrant_url, "/readyz")),
        # An unauthenticated S3 request is refused, which still proves the endpoint is up.
        ("object_storage", False, http(settings.s3_endpoint_url, "/", any_status=True)),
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
