"""Validation against the canonical schemas.

Pydantic models check shape and enums. Cross-field safety rules (for example "SUPPORTED needs a
verifier run and a citation") exist only as if/then clauses in the JSON Schema, so anything that
crosses a component boundary must go through validate() or parse(), not only a model constructor.
"""

import json
from functools import lru_cache
from importlib.resources import files
from typing import Any, TypeVar

from jsonschema import Draft202012Validator
from pydantic import BaseModel

CONTRACT_VERSION = "1.0.0"

_BUNDLE: dict[str, Any] = json.loads(
    files("vaidya_contracts").joinpath("contracts.bundle.json").read_text("utf-8")
)
CONTRACT_NAMES: tuple[str, ...] = tuple(_BUNDLE["x-contracts"])

M = TypeVar("M", bound=BaseModel)


class ContractError(ValueError):
    """Payload violates a shared contract. Messages name paths only, never clinical values."""

    def __init__(self, contract: str, problems: list[str]) -> None:
        self.contract = contract
        self.problems = problems
        super().__init__(f"{contract}: {'; '.join(problems)}")


@lru_cache
def _validator(contract: str) -> Draft202012Validator:
    if contract not in CONTRACT_NAMES:
        raise KeyError(f"unknown contract {contract!r}")
    return Draft202012Validator(
        {"$ref": f"#/$defs/{contract}", "$defs": _BUNDLE["$defs"]},
        format_checker=Draft202012Validator.FORMAT_CHECKER,
    )


def validate(contract: str, payload: Any) -> None:
    """Raise ContractError unless payload satisfies the canonical schema."""
    problems = [
        f"{e.json_path} violates {e.validator}" for e in _validator(contract).iter_errors(payload)
    ]
    if problems:
        raise ContractError(contract, sorted(problems))


def parse(model: type[M], payload: dict[str, Any]) -> M:
    """Validate against the canonical schema, then build the generated model."""
    validate(model.__name__, payload)
    return model.model_validate(payload)
