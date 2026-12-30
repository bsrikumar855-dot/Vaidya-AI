"""E19: an independent model labels passages; code, not the model, derives the verdict.

The verifier receives the claim text and passages only. Every passage comes from the evidence store
and every citation it yields is checked by E12 before it can count.
"""

import re
from typing import Any
from uuid import uuid4

from jsonschema import Draft202012Validator

from intelligence.contracts.base import (
    BaseEngine,
    EngineFailure,
    Operation,
    Outcome,
    unavailable,
)
from intelligence.contracts.build import dump, error, limitation, record, stable_id
from intelligence.contracts.engine import InputValidationError, run_engine
from intelligence.contracts.services import LLMResponse
from intelligence.engines.model_routing.engine import same_model
from intelligence.engines.safety.inputs import one
from intelligence.prompts import data_block, load
from intelligence.providers.literature.text import looks_like_instructions
from intelligence.providers.llm.base import ProviderError
from intelligence.providers.llm.policy import external_refusal
from vaidya_contracts.models import (
    Citation,
    ClinicalClaim,
    EngineRequest,
    EngineResult,
    ErrorCode,
    EvidenceChunk,
    ModelReference,
    VerificationResult,
)

PROMPT = "verification.v1"
TOP_K = 5
SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["labels"],
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["passage_id", "stance", "quote"],
                "properties": {
                    "passage_id": {"type": "string"},
                    "stance": {"enum": ["SUPPORTS", "CONTRADICTS", "NEUTRAL"]},
                    "quote": {"type": "string"},
                },
            },
        }
    },
}
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _stems(text: str) -> set[str]:
    return {w[:4] for w in re.findall(r"[a-z]{4,}", text.casefold())}


def _substantive(quote: str, claim: str) -> bool:
    """A quote of a word or two, or sharing no terms with the claim, cannot carry a verdict."""
    wanted = _stems(claim)
    return len(quote.split()) >= 3 and bool(_stems(quote) & wanted)


def derive_verdict(supporting: int, contradicting: int) -> str:
    """The verdict table of CLAIM_VERIFICATION.md. There is no majority vote."""
    if supporting and contradicting:
        return "CONFLICTING"
    if supporting:
        return "SUPPORTED"
    return "REFUTED" if contradicting else "INSUFFICIENT_EVIDENCE"


class VerificationEngine(BaseEngine):
    engine_id = "E19"

    def operations(self) -> dict[str, Operation]:
        return {"verify_claim": self.verify_claim}

    def verify_claim(self, request: EngineRequest) -> Outcome:
        claim = one(request, ClinicalClaim, request.payload.get("claim"))
        if claim.execution_mode.value != "LIVE":
            raise InputValidationError("only a LIVE claim can be verified")
        generator_run = request.payload.get("generator_run_id")
        if generator_run is not None and str(generator_run) == str(request.id):
            raise InputValidationError("the verifier run must differ from the generator run")
        raw = request.payload.get("generator_model")
        try:
            generator = ModelReference.model_validate(raw) if raw else None
        except ValueError as exc:
            raise InputValidationError("generator_model must be a ModelReference") from exc

        if reason := self._not_independent(request, claim, generator):
            code, message = reason
            return self._unavailable(request, claim, generator_run, code, message)

        own = self._check(request, list(claim.citations))
        if any(c.integrity_status.value == "INVALID" for c in own):
            # SAFE-05: the claim is rejected and its record kept.
            return self._finish(
                request,
                claim,
                own,
                generator_run,
                verdict="INSUFFICIENT_EVIDENCE",
                rationale="A citation of the claim failed the integrity check.",
                errors=[(ErrorCode.CITATION_INVALID, "The claim cites a passage that is invalid.")],
            )
        passages = self._passages(request, claim)
        if not passages:
            return self._finish(
                request,
                claim,
                own,
                generator_run,
                verdict="INSUFFICIENT_EVIDENCE",
                rationale="No passage was found for this claim.",
                errors=[(ErrorCode.EVIDENCE_NOT_FOUND, "No passage was found.")],
            )
        keys = {f"p{n}": chunk for n, chunk in enumerate(passages, 1)}
        data = {
            "claim": claim.text,
            "passages": [{"id": k, "text": c.text} for k, c in keys.items()],
        }
        provider = self.services.verifier
        assert provider is not None  # noqa: S101 - checked by _not_independent
        try:
            response = provider.complete_json(
                load(PROMPT), data_block(data), SCHEMA, timeout_s=request.timeout_ms / 1000
            )
        except ProviderError as exc:
            if exc.code is ErrorCode.MODEL_OUTPUT_INVALID:
                raise EngineFailure(exc.code, exc.message) from exc
            return self._unavailable(request, claim, generator_run, exc.code, exc.message)
        if generator and same_model(response.model, generator.model_id):
            return self._unavailable(
                request,
                claim,
                generator_run,
                ErrorCode.VERIFIER_UNAVAILABLE,
                "The verifier answered with the generator's model.",
            )

        if not Draft202012Validator(SCHEMA).is_valid(response.data):
            raise EngineFailure(
                ErrorCode.MODEL_OUTPUT_INVALID, "The verifier output was malformed."
            )
        candidates, notes = self._citations(request, claim, keys, response)
        checked = self._check(request, candidates)
        valid = [c for c in checked if c.integrity_status.value == "VALID"]
        if len(valid) < len(checked):
            notes["CITATIONS_REJECTED"] = "Verifier quotes that failed the integrity check."
        supporting = [c for c in valid if c.stance.value == "SUPPORTS"]
        contradicting = [c for c in valid if c.stance.value == "CONTRADICTS"]
        return self._finish(
            request,
            claim,
            own + valid,
            generator_run,
            verdict=derive_verdict(len(supporting), len(contradicting)),
            rationale=(
                f"{len(supporting)} supporting and {len(contradicting)} contradicting valid "
                f"citation(s) from {len(passages)} passage(s). Supported by cited passages does "
                "not mean medically true."
            ),
            supporting=supporting,
            contradicting=contradicting,
            response=response,
            notes=notes,
        )

    def _not_independent(
        self, request: EngineRequest, claim: ClinicalClaim, generator: ModelReference | None
    ) -> tuple[ErrorCode, str] | None:
        provider = self.services.verifier
        if provider is None:
            return ErrorCode.VERIFIER_UNAVAILABLE, "No verifier provider is configured."
        if claim.origin.value == "GENERATED" and generator is None:
            return ErrorCode.VERIFIER_UNAVAILABLE, "The generator model is unknown."
        configured = self.services.generator
        others = [generator.model_id] if generator else []
        if claim.origin.value == "GENERATED" and configured:
            others.append(configured.model)
        if any(same_model(provider.model, other) for other in others):
            return ErrorCode.VERIFIER_UNAVAILABLE, "The verifier must be a different model."
        if refusal := external_refusal(provider, request, self.services):
            return ErrorCode.FORBIDDEN, refusal
        return None

    def _call(
        self, request: EngineRequest, engine_id: str, operation: str, **payload: Any
    ) -> EngineResult:
        sub = request.model_copy(
            update={
                "id": uuid4(),
                "engine_id": engine_id,
                "operation": operation,
                "payload": payload,
            }
        )
        return run_engine(sub, self.services)

    def _passages(self, request: EngineRequest, claim: ClinicalClaim) -> list[EvidenceChunk]:
        """Own retrieval through E09, plus the passages the claim cites. Retracted ones are out."""
        store = self.services.evidence
        if store is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No evidence store is configured.")
        result = self._call(
            request,
            "E09",
            "retrieve",
            query=claim.text,
            top_k=TOP_K,
            data_classification=request.payload.get("data_classification"),
        )
        if result.status.value not in ("SUCCEEDED", "PARTIAL", "ABSTAINED"):
            raise unavailable(
                ErrorCode.DEPENDENCY_UNAVAILABLE, "Evidence retrieval is unavailable."
            )
        cited = [store.chunk(c.evidence_chunk_id) for c in claim.citations]
        chunks = {c.id: c for c in [*cited, *result.evidence] if c is not None}
        usable = []
        for chunk in chunks.values():
            source = store.source(chunk.evidence_source_id)
            if source is not None and source.retracted is not True:
                usable.append(chunk)
        return usable

    def _check(self, request: EngineRequest, citations: list[Citation]) -> list[Citation]:
        """E12 integrity check. A citation E12 does not return as VALID never counts."""
        if not citations:
            return []
        result = self._call(
            request, "E12", "check_citations", citations=[dump(c) for c in citations]
        )
        if result.status.value not in ("SUCCEEDED", "PARTIAL"):
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "Citation checking is unavailable.")
        status = {c.id: c.integrity_status for c in result.citations}
        if set(status) != {c.id for c in citations}:
            raise unavailable(
                ErrorCode.DEPENDENCY_UNAVAILABLE, "Citation checking returned an incomplete result."
            )
        return [c.model_copy(update={"integrity_status": status[c.id]}) for c in citations]

    def _citations(
        self,
        request: EngineRequest,
        claim: ClinicalClaim,
        passages: dict[str, EvidenceChunk],
        response: LLMResponse,
    ) -> tuple[list[Citation], dict[str, str]]:
        notes: dict[str, str] = {}
        found: dict[Any, Citation] = {}
        numbers = set(_NUMBER.findall(claim.text))
        weak_against = False
        for label in response.data["labels"]:
            chunk = passages.get(label["passage_id"])
            stance, quote = label["stance"], label["quote"].strip()
            if chunk is None:
                notes["UNKNOWN_PASSAGE_IGNORED"] = "The verifier named a passage it was not given."
                continue
            if stance == "NEUTRAL":
                continue
            if not quote:
                notes["LABEL_WITHOUT_QUOTE"] = "A label without a quote was ignored."
                continue
            if stance == "SUPPORTS" and not numbers <= set(_NUMBER.findall(quote)):
                notes["NUMBER_NOT_IN_QUOTE"] = "A number in the claim is absent from the quote."
                continue
            if looks_like_instructions(chunk.text):
                notes["INSTRUCTION_LIKE_PASSAGE"] = (
                    "A passage that reads as an instruction was ignored."
                )
                weak_against = weak_against or stance != "SUPPORTS"
                continue
            if not _substantive(quote, claim.text):
                notes["QUOTE_TOO_WEAK"] = "A quote too short or unrelated to the claim was ignored."
                weak_against = weak_against or stance != "SUPPORTS"
                continue
            found[(chunk.id, stance)] = record(
                Citation,
                request,
                self.engine_id,
                self.version,
                id=stable_id(request.id, chunk.id, stance),
                parents=[claim.id, chunk.id],
                evidence_source_id=str(chunk.evidence_source_id),
                evidence_chunk_id=str(chunk.id),
                quoted_text=quote,
                integrity_status="UNCHECKED",
                stance=stance,
            )
        if weak_against:
            # Ignoring an objection must never leave the claim looking supported.
            found = {key: c for key, c in found.items() if key[1] != "SUPPORTS"}
        return list(found.values()), notes

    def _unavailable(
        self,
        request: EngineRequest,
        claim: ClinicalClaim,
        generator_run: Any,
        code: ErrorCode,
        message: str,
    ) -> Outcome:
        """SAFE-07. E12 still runs on the claim's own citations when it can."""
        try:
            own = self._check(request, list(claim.citations))
        except EngineFailure:
            own = list(claim.citations)
        errors = [(ErrorCode.VERIFIER_UNAVAILABLE, message)]
        if code is not ErrorCode.VERIFIER_UNAVAILABLE:
            errors.append((code, message))
        return self._finish(
            request,
            claim,
            own,
            generator_run,
            verdict="VERIFIER_UNAVAILABLE",
            rationale="The claim was not verified.",
            errors=errors,
        )

    def _finish(
        self,
        request: EngineRequest,
        claim: ClinicalClaim,
        citations: list[Citation],
        generator_run: Any,
        *,
        verdict: str,
        rationale: str,
        supporting: list[Citation] | None = None,
        contradicting: list[Citation] | None = None,
        response: LLMResponse | None = None,
        notes: dict[str, str] | None = None,
        errors: list[tuple[ErrorCode, str]] | None = None,
    ) -> Outcome:
        errors, notes = errors or [], dict(notes or {})
        down = verdict == "VERIFIER_UNAVAILABLE"
        model = None
        if response:
            model = ModelReference(
                model_id=response.model,
                version=response.model,
                checksum_sha256=None,
                provider=response.provider,
            )
            if not response.cost_usd:
                notes["COST_NOT_PRICED"] = "No price is configured for this model."
        limitations = [limitation(c, m) for c, m in notes.items()]
        verification = record(
            VerificationResult,
            request,
            self.engine_id,
            self.version,
            parents=[claim.id],
            claim_id=str(claim.id),
            verdict=verdict,
            verifier_run_id=str(request.id) if response else None,
            generator_run_id=None if generator_run is None else str(generator_run),
            verifier_model=dump(model) if model else None,
            supporting_citations=[dump(c) for c in supporting or []],
            contradicting_citations=[dump(c) for c in contradicting or []],
            rationale=rationale,
            confidence=None,
            errors=[dump(error(c, m, self.engine_id)) for c, m in errors],
            execution_mode="UNAVAILABLE" if down else "LIVE",
            limitations=[dump(x) for x in limitations],
            requires_review=True,
        )
        updated = one(
            request,
            ClinicalClaim,
            dump(claim)
            | {
                "citations": [dump(c) for c in citations],
                "verification_status": "UNVERIFIED" if down else verdict,
                "verification_result_id": str(verification.id),
                "requires_review": True,
            },
        )
        return Outcome(
            citations=citations,
            output={"verification": dump(verification), "claim": dump(updated)},
            limitations=limitations,
            errors=errors,
            partial=bool(errors),
            model=model,
            input_tokens=response.input_tokens if response else 0,
            output_tokens=response.output_tokens if response else 0,
            cost_usd=response.cost_usd if response else 0.0,
        )
