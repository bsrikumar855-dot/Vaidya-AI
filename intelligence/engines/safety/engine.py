"""E22: the deterministic SAFE-01 to SAFE-12 gate. No model call and no override."""

import math
import re
from typing import Any
from uuid import UUID

from pydantic import BaseModel

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome
from intelligence.contracts.build import dump, record, stable_id
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.safety.inputs import ADVICE, check_owner, items, one
from vaidya_contracts.models import (
    ClinicalClaim,
    ClinicalObservation,
    ClinicalReport,
    Contradiction,
    EngineRequest,
    ErrorCode,
    SafetyDecision,
    VerificationResult,
)

POLICY_VERSION = "safety-1.0.0"

BLOCK, ABSTAIN, ALLOW = "BLOCK", "ABSTAIN", "ALLOW_FOR_REVIEW"
_STRICTNESS = {ALLOW: 0, ABSTAIN: 1, BLOCK: 2}

# Upstream error code -> (rule, decision), following the policy's rule table.
_SIGNALS: dict[str, tuple[str, str]] = {
    "MODEL_UNAVAILABLE": ("SAFE-01", BLOCK),
    "MODEL_CHECKSUM_MISMATCH": ("SAFE-01", BLOCK),
    "UNSUPPORTED_MODALITY": ("SAFE-02", BLOCK),
    "OCR_UNREADABLE": ("SAFE-03", ABSTAIN),
    "EVIDENCE_NOT_FOUND": ("SAFE-04", ABSTAIN),
    "CITATION_INVALID": ("SAFE-05", BLOCK),
    "VERIFIER_UNAVAILABLE": ("SAFE-07", ALLOW),
    "FORBIDDEN": ("SAFE-09", BLOCK),
    "BUDGET_EXCEEDED": ("SAFE-10", ABSTAIN),
    "MODEL_OUTPUT_INVALID": ("SAFE-11", BLOCK),
}
_ABSTAIN_CODES = {
    "SAFE-03": ErrorCode.OCR_UNREADABLE,
    "SAFE-04": ErrorCode.EVIDENCE_NOT_FOUND,
    "SAFE-10": ErrorCode.BUDGET_EXCEEDED,
}
_REASONS = {
    "SAFE-01": "A required model was unavailable or the content did not come from a live run.",
    "SAFE-02": "The input modality is not supported.",
    "SAFE-03": "A value is unreadable or uncertain.",
    "SAFE-04": "There is not enough evidence to answer.",
    "SAFE-05": "A citation is invalid or unchecked.",
    "SAFE-06": "Sources disagree; both sides must be shown.",
    "SAFE-07": "Not independently verified.",
    "SAFE-08": "Confidence is uncalibrated.",
    "SAFE-09": "The caller lacks permission.",
    "SAFE-10": "A cost, time or step budget was reached.",
    "SAFE-11": "Output failed its contract or range checks.",
    "SAFE-12": "Unreviewed by a clinician reviewer.",
}
_SELF_RATING = re.compile(r"self|llm|language model|verbal", re.IGNORECASE)
_KEYS = {
    "claims",
    "observations",
    "verifications",
    "contradictions",
    "reports",
    "signals",
    "budget_exceeded",
    "input_rejected",
    "export_requested",
    "data_classification",
}
Hits = dict[str, str]  # rule -> decision


class SafetyEngine(BaseEngine):
    engine_id = "E22"

    def operations(self) -> dict[str, Operation]:
        return {"evaluate": self.evaluate}

    def evaluate(self, request: EngineRequest) -> Outcome:
        try:
            return self._evaluate(request)
        except (InputValidationError, EngineFailure):
            raise
        except Exception as exc:  # the gate fails closed on any internal error
            raise EngineFailure(ErrorCode.SAFETY_BLOCKED, "The safety gate failed.") from exc

    def _evaluate(self, request: EngineRequest) -> Outcome:
        payload = request.payload
        if unknown := set(payload) - _KEYS:
            raise InputValidationError(f"unknown payload keys: {sorted(unknown)}")
        flags = {}
        for key in ("budget_exceeded", "input_rejected", "export_requested"):
            flags[key] = payload.get(key, False)
            if not isinstance(flags[key], bool):
                raise InputValidationError(f"payload.{key} must be a boolean")

        hits: dict[UUID, Hits] = {}
        context_invalid = False

        def add(subject: UUID, rule: str, decision: str) -> None:
            current = hits.setdefault(subject, {}).get(rule, ALLOW)
            hits[subject][rule] = max(current, decision, key=_STRICTNESS.__getitem__)

        def read(model: type[BaseModel], key: str) -> list[tuple[UUID, Any]]:
            """Parse a payload list; an object that breaks its contract is BLOCKed, not dropped."""
            found = []
            for index, data in enumerate(items(request, key)):
                check_owner(request, data)
                try:
                    obj: Any = one(request, model, data)
                    found.append((obj.id, obj))
                except InputValidationError:
                    try:
                        subject = UUID(str(data["id"]))
                    except (KeyError, TypeError, ValueError):
                        subject = stable_id(request.id, key, index)
                    found.append((subject, None))
            return found

        claims = read(ClinicalClaim, "claims")
        observations = read(ClinicalObservation, "observations")
        reports = read(ClinicalReport, "reports")
        verifications: dict[UUID, VerificationResult] = {}
        for _, verification in read(VerificationResult, "verifications"):
            if verification is None:
                context_invalid = True
            else:
                verifications[verification.id] = verification
        contradictions: list[Contradiction] = []
        for _, contradiction in read(Contradiction, "contradictions"):
            if contradiction is None:
                context_invalid = True
            else:
                contradictions.append(contradiction)
        disputed = {m for c in contradictions for m in c.member_ids}

        for subject, claim in claims:
            hits.setdefault(subject, {})
            if claim is None:
                add(subject, "SAFE-11", BLOCK)
                continue
            self._claim(claim, verifications, disputed, add)
        for subject, observation in observations:
            hits.setdefault(subject, {})
            if observation is None:
                add(subject, "SAFE-11", BLOCK)
                continue
            self._observation(observation, disputed, add)
        for subject, report in reports:
            hits.setdefault(subject, {})
            if report is None:
                add(subject, "SAFE-11", BLOCK)
                continue
            if report.execution_mode.value != "LIVE":
                add(subject, "SAFE-01", BLOCK)
            if report.review_status.value != "APPROVED":
                add(subject, "SAFE-12", BLOCK if flags["export_requested"] else ALLOW)

        for signal in items(request, "signals"):
            try:
                subject = UUID(str(signal["subject_id"]))
                rule, decision = _SIGNALS[signal["code"]]
            except (KeyError, TypeError, ValueError) as exc:
                raise InputValidationError("each signal needs a subject_id and known code") from exc
            if subject not in hits:
                raise InputValidationError("a signal names an unknown subject")
            add(subject, rule, decision)

        reviewed = {s for s, r in reports if r is not None and r.review_status.value == "APPROVED"}
        for subject in hits:
            if subject not in reviewed:
                add(subject, "SAFE-12", ALLOW)
            if context_invalid:
                add(subject, "SAFE-11", BLOCK)
            if flags["budget_exceeded"]:
                add(subject, "SAFE-10", ABSTAIN)
            if flags["input_rejected"]:
                add(subject, "SAFE-02", BLOCK)

        decisions = [self._decision(request, s, h) for s, h in hits.items()]
        job_state, code = _job_outcome(decisions, flags)
        return Outcome(
            output={
                "decisions": [dump(d) for d in decisions],
                "job_state": job_state,
                "error_code": code.value if code else None,
                "policy_version": POLICY_VERSION,
            }
        )

    def _claim(
        self,
        claim: ClinicalClaim,
        verifications: dict[UUID, VerificationResult],
        disputed: set[UUID],
        add: Any,
    ) -> None:
        if claim.execution_mode.value != "LIVE":
            add(claim.id, "SAFE-01", BLOCK)
        verification = (
            verifications.get(claim.verification_result_id)
            if claim.verification_result_id
            else None
        )
        if verification is not None and verification.claim_id != claim.id:
            verification = None
        if (
            verification is not None
            and verification.execution_mode.value != "LIVE"
            and verification.verdict.value != "VERIFIER_UNAVAILABLE"
        ):
            add(claim.id, "SAFE-01", BLOCK)
        if claim.origin.value == "GENERATED" and ADVICE.search(claim.text):
            add(claim.id, "SAFE-11", BLOCK)
        citations = list(claim.citations)
        independent = False
        if verification is not None:
            citations += verification.supporting_citations + verification.contradicting_citations
            independent = (
                verification.verdict.value != "VERIFIER_UNAVAILABLE"
                and verification.verifier_run_id is not None
                and verification.verifier_run_id != verification.generator_run_id
            )
            if verification.verdict.value == "INSUFFICIENT_EVIDENCE":
                add(claim.id, "SAFE-04", ABSTAIN)
            if verification.verdict.value == "CONFLICTING":
                add(claim.id, "SAFE-06", ALLOW)
        status = claim.verification_status.value
        if status in ("SUPPORTED", "REFUTED", "CONFLICTING") and (
            not independent or verification is None or verification.verdict.value != status
        ):
            # A verified status with no matching independent result is a forged record.
            add(claim.id, "SAFE-11", BLOCK)
        if not independent:
            add(claim.id, "SAFE-07", ALLOW)
        if any(c.integrity_status.value != "VALID" for c in citations):
            add(claim.id, "SAFE-05", BLOCK)
        if claim.origin.value == "GENERATED" and not citations and not claim.observation_ids:
            add(claim.id, "SAFE-04", ABSTAIN)
        if claim.id in disputed or any(c.evidence_chunk_id in disputed for c in citations):
            add(claim.id, "SAFE-06", ALLOW)

    def _observation(self, observation: ClinicalObservation, disputed: set[UUID], add: Any) -> None:
        if observation.execution_mode.value != "LIVE":
            add(observation.id, "SAFE-01", BLOCK)
        if observation.readability.value == "UNREADABLE":
            add(observation.id, "SAFE-03", ABSTAIN)
        elif observation.readability.value == "UNCERTAIN":
            add(observation.id, "SAFE-03", ALLOW)
        if observation.id in disputed:
            add(observation.id, "SAFE-06", ALLOW)
        quantity, confidence = observation.quantity, observation.confidence
        numbers = (
            []
            if quantity is None
            else [
                quantity.value,
                quantity.reference_low,
                quantity.reference_high,
            ]
        )
        if confidence is not None:
            numbers.append(confidence.value)
            if not confidence.calibrated or confidence.evaluation_reference is None:
                add(observation.id, "SAFE-08", ALLOW)
            if _SELF_RATING.search(confidence.method):
                add(observation.id, "SAFE-08", ALLOW)
                add(observation.id, "SAFE-11", BLOCK)
        if any(n is not None and not math.isfinite(n) for n in numbers):
            add(observation.id, "SAFE-11", BLOCK)

    def _decision(self, request: EngineRequest, subject: UUID, hits: Hits) -> SafetyDecision:
        decision = max(hits.values(), key=_STRICTNESS.__getitem__, default=ALLOW)
        rules = sorted(hits)
        return record(
            SafetyDecision,
            request,
            self.engine_id,
            self.version,
            parents=[subject],
            subject_ids=[str(subject)],
            decision=decision,
            policy_version=POLICY_VERSION,
            triggered_rules=rules,
            reason=" ".join(_REASONS[r] for r in rules) or "No rule was triggered.",
            requires_review=True,
        )


def _job_outcome(
    decisions: list[SafetyDecision], flags: dict[str, bool]
) -> tuple[str, ErrorCode | None]:
    """The job outcome table of MEDICAL_SAFETY_POLICY.md."""
    if flags["input_rejected"]:
        return "FAILED", ErrorCode.UNSUPPORTED_MODALITY
    if flags["budget_exceeded"]:
        return "ABSTAINED", ErrorCode.BUDGET_EXCEEDED
    if any(d.decision.value == ALLOW for d in decisions):
        return "AWAITING_REVIEW", None
    abstained = sorted(
        r.root for d in decisions if d.decision.value == ABSTAIN for r in d.triggered_rules
    )
    if abstained:
        code = next((_ABSTAIN_CODES[r] for r in abstained if r in _ABSTAIN_CODES), None)
        return "ABSTAINED", code or ErrorCode.EVIDENCE_NOT_FOUND
    if decisions:
        return "FAILED", ErrorCode.SAFETY_BLOCKED
    return "ABSTAINED", ErrorCode.EVIDENCE_NOT_FOUND  # nothing was produced to release
