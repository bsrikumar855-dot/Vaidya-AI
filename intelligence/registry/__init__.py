"""Canonical engine and agent registries. A listed component is a specification, not a capability."""

from functools import lru_cache
from importlib.resources import files
from typing import Any

import yaml

from intelligence.registry.models import ModelUnavailableError, load_manifests, require_model
from intelligence.registry.specs import AgentSpec, EngineSpec

__all__ = [
    "AgentSpec",
    "EngineSpec",
    "ModelUnavailableError",
    "load_agents",
    "load_engines",
    "load_manifests",
    "require_model",
]


def _read(name: str) -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load(
        files("intelligence.registry").joinpath(name).read_text("utf-8")
    )
    return data


@lru_cache
def load_engines() -> tuple[EngineSpec, ...]:
    return tuple(EngineSpec.model_validate(e) for e in _read("engines.yaml")["engines"])


@lru_cache
def load_agents() -> tuple[AgentSpec, ...]:
    """Load agents; rules shared by all agents are merged into each specification."""
    data = _read("agents.yaml")
    common = data["common"]
    return tuple(
        AgentSpec.model_validate(
            {
                **a,
                "forbidden_actions": [*a["forbidden_actions"], *common["forbidden_actions"]],
                "acceptance": [*a["acceptance"], *common["acceptance"]],
            }
        )
        for a in data["agents"]
    )
