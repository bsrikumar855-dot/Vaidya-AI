"""Sealing, verifying and validating checkpoints. Nothing loaded is trusted until it passes here."""

import hashlib
import hmac
import json
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from intelligence.contracts.services import Services
from vaidya_contracts import parse
from vaidya_contracts.models import (
    AnalysisRequest,
    ClinicalClaim,
    ClinicalObservation,
    Contradiction,
    EngineError,
    EngineResult,
    ErrorCode,
    EvidenceChunk,
    JobEvent,
    JobState,
    VerificationResult,
)

FORMAT = 1
MIN_KEY_BYTES = 16
# Every other state is finished or waiting for a person, and is never revived.
RESUMABLE = {JobState.PROCESSING, JobState.VERIFYING}
_OWNED: dict[str, type[BaseModel]] = {
    "observations": ClinicalObservation,
    "claims": ClinicalClaim,
    "verifications": VerificationResult,
    "contradictions": Contradiction,
}


class CheckpointError(RuntimeError):
    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


def require_key(services: Services) -> bytes:
    key = services.checkpoint_key
    if key is None or len(key) < MIN_KEY_BYTES:
        raise CheckpointError(
            ErrorCode.DEPENDENCY_UNAVAILABLE,
            f"Checkpoints need a checkpoint_key of at least {MIN_KEY_BYTES} bytes.",
        )
    return key


def _canonical(data: Any) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def request_digest(request: AnalysisRequest) -> str:
    return hashlib.sha256(_canonical(request.model_dump(mode="json"))).hexdigest()


def seal(body: dict[str, Any], key: bytes) -> dict[str, Any]:
    # Round trip first, so the MAC covers exactly what a store will hand back.
    plain = json.loads(_canonical(body))
    return {"body": plain, "mac": hmac.new(key, _canonical(plain), "sha256").hexdigest()}


def open_checkpoint(
    services: Services, request: AnalysisRequest, run_id: UUID, steps: int
) -> dict[str, Any]:
    """The verified body of a resumable checkpoint for exactly this request."""
    if services.checkpoints is None:
        raise CheckpointError(
            ErrorCode.DEPENDENCY_UNAVAILABLE, "No checkpoint store is configured."
        )
    key = require_key(services)
    sealed = services.checkpoints.load(request.workspace_id, run_id)
    if sealed is None:
        raise CheckpointError(ErrorCode.NOT_FOUND, "There is no checkpoint for this run.")
    invalid = CheckpointError(ErrorCode.VALIDATION_FAILED, "The checkpoint failed validation.")
    try:
        body = sealed["body"]
        expected = hmac.new(key, _canonical(body), "sha256").hexdigest()
        if not hmac.compare_digest(expected, str(sealed["mac"])):
            raise invalid
        if body["format"] != FORMAT or body["run_id"] != str(run_id):
            raise invalid
        owner = (str(request.workspace_id), str(request.case_id) if request.case_id else None)
        if (body["workspace_id"], body["case_id"]) != owner:
            raise CheckpointError(
                ErrorCode.FORBIDDEN, "The checkpoint belongs to another workspace or case."
            )
        if body["request_sha256"] != request_digest(request):
            raise CheckpointError(
                ErrorCode.VALIDATION_FAILED, "The checkpoint was made for a different request."
            )
        if JobState(body["state"]) not in RESUMABLE:
            raise CheckpointError(
                ErrorCode.INVALID_STATE_TRANSITION,
                f"A run in state {body['state']} cannot be resumed.",
            )
        if not 0 <= body["cursor"] <= steps or body["item"] < 0:
            raise invalid
        _check_records(body, owner)
    except CheckpointError:
        raise
    except Exception as exc:  # wrong shape, type or contract; do not echo the content
        raise invalid from exc
    return dict(body)


def _check_records(body: dict[str, Any], owner: tuple[str, str | None]) -> None:
    context = body["context"]
    groups: list[tuple[type[BaseModel], list[Any], bool]] = [
        (model, context[name], True) for name, model in _OWNED.items()
    ]
    groups += [
        (EvidenceChunk, context["evidence"], False),
        (JobEvent, body["events"], True),
        (EngineResult, body["results"], True),
        (EngineError, body["errors"], False),
    ]
    for model, records, owned in groups:
        for data in records:
            parse(model, data)
            if owned and (data["workspace_id"], data["case_id"]) != owner:
                raise CheckpointError(
                    ErrorCode.FORBIDDEN, "The checkpoint holds a record from another owner."
                )
