"""LLM provider registry. Nothing is configured by default; a caller names provider and model."""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

from intelligence.providers.llm.adapters import OpenAICompatibleProvider
from intelligence.providers.llm.base import HTTPProvider, Prices, ProviderError
from intelligence.providers.llm.policy import external_refusal
from vaidya_contracts.models import ErrorCode


@dataclass(frozen=True)
class ProviderSpec:
    adapter: type[HTTPProvider]
    base_url: str | None
    key_env: str | None


PROVIDERS: dict[str, ProviderSpec] = {
    "groq": ProviderSpec(
        OpenAICompatibleProvider, "https://api.groq.com/openai/v1", "GROQ_API_KEY"
    ),
    "openai": ProviderSpec(OpenAICompatibleProvider, "https://api.openai.com/v1", "OPENAI_API_KEY"),
    "gemini": ProviderSpec(
        OpenAICompatibleProvider,
        "https://generativelanguage.googleapis.com/v1beta/openai",
        "GEMINI_API_KEY",
    ),
    "local": ProviderSpec(OpenAICompatibleProvider, None, None),
}


def create_provider(
    name: str,
    model: str,
    *,
    base_url: str | None = None,
    env: Mapping[str, str] | None = None,
    prices: Prices | None = None,
    **options: Any,
) -> HTTPProvider:
    """Build the named adapter. An unknown name, missing key or URL raises; nothing is substituted."""
    spec = PROVIDERS.get(name)
    url = base_url or (spec.base_url if spec else None)
    if spec is None or not url or not model:
        raise ProviderError(ErrorCode.MODEL_UNAVAILABLE, f"Provider {name!r} is not configured.")
    key = (os.environ if env is None else env).get(spec.key_env) if spec.key_env else None
    if spec.key_env and not key:
        raise ProviderError(ErrorCode.MODEL_UNAVAILABLE, f"{spec.key_env} is not set.")
    host = urlsplit(url).hostname
    return spec.adapter(
        name,
        model,
        base_url=url,
        api_key=key,
        external=host not in ("localhost", "127.0.0.1", "::1"),
        prices=prices,
        **options,
    )


__all__ = [
    "PROVIDERS",
    "OpenAICompatibleProvider",
    "ProviderError",
    "ProviderSpec",
    "create_provider",
    "external_refusal",
]
