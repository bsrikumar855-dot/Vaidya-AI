"""Implementation status of the 12 product modules.

A module becomes WORKING here only together with acceptance-test evidence in
docs/development/REQUIREMENTS_TRACEABILITY.md. Names are checked against requirements.yaml.
"""

from typing import NamedTuple

from vaidya_contracts.models import ImplementationStatus


class Module(NamedTuple):
    id: str
    name: str
    release: str
    status: ImplementationStatus


_NAMES = (
    "Authentication and Workspace Management",
    "Clinical Command Center",
    "Clinical Case Management",
    "Medical Document Intelligence Studio",
    "Medical Imaging Studio",
    "Clinical Claim Verification Studio",
    "Medical Research Copilot",
    "Multimodal Intelligence Workspace",
    "Longitudinal Case Intelligence",
    "Evidence Graph Explorer",
    "AI Execution Observatory",
    "Clinical Review and Report Studio",
)

MODULES: tuple[Module, ...] = tuple(
    Module(f"M{i:02d}", name, "V1", ImplementationStatus.NOT_STARTED)
    for i, name in enumerate(_NAMES, start=1)
)
