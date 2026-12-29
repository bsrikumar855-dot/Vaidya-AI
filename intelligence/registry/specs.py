"""Strict specification models for the engine and agent registries."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

from vaidya_contracts import CONTRACT_NAMES
from vaidya_contracts.models import ErrorCode, ImplementationStatus, ModelManifestRelease

Text = Annotated[str, Field(min_length=3)]
Texts = Annotated[tuple[Text, ...], Field(min_length=1)]
EngineRef = Annotated[str, Field(pattern=r"^E(0[1-9]|1[0-9]|2[0-4])$")]
RequirementRef = Annotated[str, Field(pattern=r"^(FR-\d{4}|(NFR|SAFE|SEC|FND)-\d{2})$")]
SafetyRef = Annotated[str, Field(pattern=r"^SAFE-(0[1-9]|1[0-2])$")]


class Spec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class FailureMode(Spec):
    when: Text
    code: ErrorCode
    then: Text
    rule: SafetyRef | None = None


class EngineDependencies(Spec):
    engines: tuple[EngineRef, ...]
    infrastructure: tuple[str, ...]


class RegistryEntry(Spec):
    name: Text
    directory: Annotated[str, Field(pattern=r"^[a-z_]+$")]
    purpose: Text
    requirements: Annotated[tuple[RequirementRef, ...], Field(min_length=1)]
    responsibilities: Texts
    input: Texts
    output: Texts
    acceptance: Texts
    release: ModelManifestRelease
    owner: Text = "claude-code"
    status: ImplementationStatus = ImplementationStatus.SCAFFOLDED

    @model_validator(mode="after")
    def _contracts_exist(self) -> "RegistryEntry":
        unknown = {*self.input, *self.output} - set(CONTRACT_NAMES)
        if unknown:
            raise ValueError(f"unknown contracts: {sorted(unknown)}")
        return self


class EngineSpec(RegistryEntry):
    id: EngineRef
    group: Annotated[
        str,
        Field(pattern="^(data_document|medical_knowledge|orchestration_reasoning|trust_safety)$"),
    ]
    operations: Annotated[dict[str, Text], Field(min_length=1)]
    non_responsibilities: Texts
    depends_on: EngineDependencies
    models: tuple[str, ...]
    workflow: Texts
    failure_modes: Annotated[tuple[FailureMode, ...], Field(min_length=1)]
    readiness: Texts
    security: Texts
    safety: Texts
    metrics: Texts


class AgentBudget(Spec):
    max_cost_usd: Annotated[float, Field(ge=0)]
    max_steps: Annotated[int, Field(ge=1)]


class AgentSpec(RegistryEntry):
    id: Annotated[str, Field(pattern="^A0[1-8]$")]
    role: Text
    engines: Annotated[tuple[EngineRef, ...], Field(min_length=1)]
    allowed_tools: Texts
    forbidden_actions: Texts
    state: Text
    prompt: Text
    routing: Text
    timeout_s: Annotated[int, Field(ge=1)]
    max_retries: Annotated[int, Field(ge=0)]
    budget: AgentBudget
    failure: Text
    human_review: Text
    evaluation: Texts
