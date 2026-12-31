"""Cited answers: only sentences backed by an intact citation are returned.

This assembles stored claims. It writes no sentence of its own. An intact citation shows the
quote exists in a live source; whether it supports the claim is the verifier's job (E19), so
every sentence carries its verification status.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from intelligence.contracts.build import dump, record
from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.safety.inputs import ADVICE
from vaidya_contracts.models import Citation, ClinicalClaim, EngineRequest, EngineRunStatus

# Errs towards splitting: an abbreviation costs a withheld sentence, never a smuggled one.
_SENTENCE_BREAK = re.compile(r"[.!?][\"')\]]*\s+\S|\n\s*\S|[a-z0-9][.!?][A-Z]")


@dataclass(frozen=True)
class CitedSentence:
    text: str
    claim_id: str
    verification_status: str
    citations: tuple[Citation, ...]


@dataclass(frozen=True)
class CitedAnswer:
    sentences: tuple[CitedSentence, ...]
    withheld: int
    abstained: bool
    requires_review: bool = True


def cited_answer(
    request: EngineRequest, claims: Sequence[ClinicalClaim], services: Services
) -> CitedAnswer:
    """Withhold every sentence without its own valid citation, and every unsupported one.

    `request` supplies the workspace, case and correlation ids. Stored integrity_status is not
    trusted: E12 rechecks each citation now, so a later retraction withholds the sentence.
    """
    kept: list[CitedSentence] = []
    for claim in claims:
        if (claim.workspace_id, claim.case_id) != (request.workspace_id, request.case_id):
            raise ValueError("a claim belongs to another workspace or case")
        text = claim.text.strip()
        if (
            not claim.citations
            or claim.execution_mode.value != "LIVE"
            or ADVICE.search(text)
            or claim.verification_status.value in ("REFUTED", "INSUFFICIENT_EVIDENCE")
            or _SENTENCE_BREAK.search(text)  # one citation list cannot be split between sentences
        ):
            continue
        check = record(
            EngineRequest,
            request,
            "E07",
            "0.1.0",
            engine_id="E12",
            operation="check_citations",
            artifact_ids=[],
            payload={"citations": [dump(c) for c in claim.citations]},
            timeout_ms=request.timeout_ms,
            max_cost_usd=0,
            allow_external_providers=False,
        )
        result = run_engine(check, services)
        if result.status not in (EngineRunStatus.SUCCEEDED, EngineRunStatus.PARTIAL):
            continue
        valid = tuple(c for c in result.citations if c.integrity_status.value == "VALID")
        stances = {c.stance.value for c in valid}
        lost_support = any(c.stance.value == "SUPPORTS" for c in claim.citations) and (
            "SUPPORTS" not in stances
        )
        disputed = claim.verification_status.value == "CONFLICTING"
        one_sided = disputed and not {"SUPPORTS", "CONTRADICTS"} <= stances
        if valid and stances != {"CONTRADICTS"} and not lost_support and not one_sided:
            kept.append(CitedSentence(text, str(claim.id), claim.verification_status.value, valid))
    return CitedAnswer(tuple(kept), len(claims) - len(kept), abstained=not kept)
