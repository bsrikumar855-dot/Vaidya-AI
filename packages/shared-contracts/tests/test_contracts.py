import json
import re
from pathlib import Path

import pytest

import vaidya_contracts
from vaidya_contracts import CONTRACT_NAMES, ContractError, models, parse, validate
from vaidya_contracts.models import JobState
from vaidya_contracts.state import (
    INITIAL_STATE,
    TERMINAL_STATES,
    TRANSITIONS,
    InvalidTransitionError,
    assert_transition,
)

EXAMPLES = Path(__file__).parents[1] / "examples"
CASES = json.loads((EXAMPLES / "invalid" / "cases.json").read_text())

EXPECTED_CONTRACTS = {
    "Artifact", "ClinicalCase", "ClinicalObservation", "ClinicalEntity", "AnalysisRequest",
    "EngineRequest", "EngineResult", "EngineError", "ModelManifest", "ModelRun", "EvidenceSource",
    "EvidenceChunk", "Citation", "ClinicalClaim", "VerificationResult", "Contradiction",
    "SafetyDecision", "WorkflowState", "WorkflowRun", "AgentRun", "JobStatus", "JobEvent",
    "ReviewRecord", "ClinicalReport", "AuditEvent", "EvaluationResult",
}  # fmt: skip


def example(contract: str) -> dict:
    name = re.sub(r"(?<!^)(?=[A-Z])", "-", contract).lower()
    return json.loads((EXAMPLES / "valid" / f"{name}.json").read_text())


def test_every_required_contract_exists() -> None:
    assert set(CONTRACT_NAMES) == EXPECTED_CONTRACTS


@pytest.mark.parametrize("contract", CONTRACT_NAMES)
def test_valid_example_round_trips_through_python(contract: str) -> None:
    model = parse(getattr(models, contract), example(contract))
    validate(contract, model.model_dump(mode="json"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['contract']}: {c['reason']}")
def test_invalid_payload_is_rejected(case: dict) -> None:
    with pytest.raises(ContractError):
        validate(case["contract"], {**example(case["contract"]), **case["override"]})


def test_error_messages_do_not_leak_values() -> None:
    with pytest.raises(ContractError) as exc:
        validate("Artifact", {**example("Artifact"), "media_type": 12345, "kind": "SECRET-VALUE"})
    assert "12345" not in str(exc.value) and "SECRET-VALUE" not in str(exc.value)


def test_state_machine_covers_every_state() -> None:
    assert set(TRANSITIONS) == set(JobState)
    assert {s for s, targets in TRANSITIONS.items() if not targets} == TERMINAL_STATES
    reachable, frontier = {INITIAL_STATE}, [INITIAL_STATE]
    while frontier:
        for target in TRANSITIONS[frontier.pop()] - reachable:
            reachable.add(target)
            frontier.append(target)
    assert reachable == set(JobState)


def test_completion_requires_verification_and_review() -> None:
    assert [s for s, t in TRANSITIONS.items() if JobState.COMPLETED in t] == [
        JobState.AWAITING_REVIEW
    ]
    assert [s for s, t in TRANSITIONS.items() if JobState.AWAITING_REVIEW in t] == [
        JobState.VERIFYING
    ]
    with pytest.raises(InvalidTransitionError):
        assert_transition(JobState.PROCESSING, JobState.COMPLETED)


def test_package_is_typed() -> None:
    assert (Path(vaidya_contracts.__file__).parent / "py.typed").exists()


def test_a_properly_verified_claim_is_accepted() -> None:
    """Positive control: the SUPPORTED cases above fail for their stated reason only."""
    result = example("VerificationResult")
    citation = {**example("Citation"), "integrity_status": "VALID"}
    validate(
        "VerificationResult",
        {
            **result,
            "verdict": "SUPPORTED",
            "verifier_run_id": result["claim_id"],
            "errors": [],
            "execution_mode": "FIXTURE",
            "supporting_citations": [citation],
        },
    )
