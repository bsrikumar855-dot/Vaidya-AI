"""Response models for the implemented foundation endpoints."""

from typing import Literal

from pydantic import BaseModel

from vaidya_contracts.models import ImplementationStatus


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class DependencyCheck(BaseModel):
    name: str
    status: Literal["ok", "failed", "not_configured"]
    required: bool
    detail: str | None = None


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: list[DependencyCheck]


class Capability(BaseModel):
    id: str
    name: str
    kind: Literal["module", "engine", "agent", "model"]
    status: ImplementationStatus
    available: bool
    release: str
    reason: str | None


class Capabilities(BaseModel):
    service: str
    version: str
    environment: str
    disclaimer: str
    contract_version: str
    capabilities: list[Capability]
