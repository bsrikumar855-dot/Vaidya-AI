"""Shared HTTP behaviour of the LLM adapters: deadline, bounded retries, rate limits, schema check.

Errors never carry a request or response body, so no clinical text or key can reach a log.
"""

import contextlib
import json
import time
from collections.abc import Callable
from typing import Any

from jsonschema import Draft202012Validator

from intelligence.contracts.services import LLMResponse
from vaidya_contracts.models import ErrorCode

MAX_RETRY_AFTER_S = 20.0

# model id -> (USD per million input tokens, USD per million output tokens). Configured, never guessed.
Prices = dict[str, tuple[float, float]]


class ProviderError(RuntimeError):
    def __init__(self, code: ErrorCode, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable


class HTTPProvider:
    name: str
    model: str
    external: bool

    def __init__(
        self,
        name: str,
        model: str,
        *,
        base_url: str,
        api_key: str | None,
        external: bool,
        prices: Prices | None = None,
        max_retries: int = 2,
        transport: Any = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.name, self.model, self.external = name, model, external
        self.base_url = base_url.rstrip("/")
        self._api_key, self._prices = api_key, prices or {}
        self._max_retries, self._transport, self._sleep = max_retries, transport, sleep

    def _request(self, system: str, user: str) -> tuple[str, dict[str, str], dict[str, Any]]:
        """Return url, headers and JSON body."""
        raise NotImplementedError

    def _parse(self, data: dict[str, Any]) -> tuple[str, str, int, int]:
        """Return text, model id, input tokens and output tokens."""
        raise NotImplementedError

    def complete_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout_s: float
    ) -> LLMResponse:
        """Return schema-valid JSON or raise ProviderError. Invalid output is retried once."""
        system = f"{system}\n\nReply with one JSON object matching this JSON Schema:\n{json.dumps(schema)}"
        deadline = time.monotonic() + timeout_s
        validator = Draft202012Validator(schema)
        tokens_in = tokens_out = 0
        for _ in range(2):
            data = self._post(system, user, deadline)
            try:
                text, model, used_in, used_out = self._parse(data)
                tokens_in, tokens_out = tokens_in + used_in, tokens_out + used_out
                parsed = json.loads(text, parse_constant=_reject_constant)
            except (KeyError, IndexError, TypeError, ValueError):
                continue
            if validator.is_valid(parsed):
                price_in, price_out = self._prices.get(self.model, (0.0, 0.0))
                return LLMResponse(
                    data=parsed,
                    provider=self.name,
                    model=model,
                    input_tokens=tokens_in,
                    output_tokens=tokens_out,
                    cost_usd=(tokens_in * price_in + tokens_out * price_out) / 1_000_000,
                )
        raise ProviderError(
            ErrorCode.MODEL_OUTPUT_INVALID, f"{self.name} output did not match the required schema."
        )

    def _post(self, system: str, user: str, deadline: float) -> dict[str, Any]:
        import httpx

        url, headers, body = self._request(system, user)
        attempt = 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ProviderError(ErrorCode.TIMEOUT, f"{self.name} timed out.", retryable=True)
            wait = 0.5 * 2**attempt
            try:
                with httpx.Client(transport=self._transport, timeout=remaining) as client:
                    response = client.post(url, headers=headers, json=body)
            except httpx.TimeoutException:
                failure = ProviderError(
                    ErrorCode.TIMEOUT, f"{self.name} timed out.", retryable=True
                )
            except httpx.HTTPError:
                failure = ProviderError(
                    ErrorCode.PROVIDER_ERROR, f"{self.name} could not be reached.", retryable=True
                )
            else:
                status = response.status_code
                if status == 200:
                    try:
                        data = response.json()
                    except ValueError:
                        data = None
                    if isinstance(data, dict):
                        return data
                    raise ProviderError(
                        ErrorCode.PROVIDER_ERROR, f"{self.name} returned an unreadable response."
                    )
                code = ErrorCode.RATE_LIMITED if status == 429 else ErrorCode.PROVIDER_ERROR
                failure = ProviderError(
                    code,
                    f"{self.name} returned HTTP {status}.",
                    retryable=status == 429 or status >= 500,
                )
                if not failure.retryable:
                    raise failure
                with contextlib.suppress(ValueError):
                    wait = max(wait, float(response.headers.get("retry-after", 0)))
            attempt += 1
            too_long = wait > MAX_RETRY_AFTER_S or time.monotonic() + wait >= deadline
            if attempt > self._max_retries or too_long:
                raise failure
            self._sleep(wait)


def _reject_constant(value: str) -> float:
    raise ValueError("non-finite number")
