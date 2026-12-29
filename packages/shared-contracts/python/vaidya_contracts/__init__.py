"""Shared Vaidya AI contracts. JSON Schema under schemas/v1 is canonical; models.py is generated."""

from vaidya_contracts import models
from vaidya_contracts.state import InvalidTransitionError, assert_transition, can_transition
from vaidya_contracts.validation import (
    CONTRACT_NAMES,
    CONTRACT_VERSION,
    ContractError,
    parse,
    validate,
)

__all__ = [
    "CONTRACT_NAMES",
    "CONTRACT_VERSION",
    "ContractError",
    "InvalidTransitionError",
    "assert_transition",
    "can_transition",
    "models",
    "parse",
    "validate",
]
