"""E15: schema-bound, grounded candidate claims. Every claim starts UNVERIFIED."""

import re
from collections import Counter
from typing import Any

from jsonschema import Draft202012Validator

from intelligence.contracts.base import (
    BaseEngine,
    EngineFailure,
    Operation,
    Outcome,
    abstain,
    unavailable,
)
from intelligence.contracts.build import dump, limitation, record, stable_id
from intelligence.contracts.engine import InputValidationError
from intelligence.contracts.services import LLMResponse
from intelligence.engines.safety.inputs import ADVICE, items, many
from intelligence.prompts import data_block, load
from intelligence.providers.llm.base import ProviderError
from intelligence.providers.llm.policy import external_refusal
from vaidya_contracts.models import (
    Citation,
    ClinicalClaim,
    ClinicalObservation,
    EngineRequest,
    EngineRunStatus,
    ErrorCode,
    EvidenceChunk,
    ModelReference,
)

PROMPT_GENERATE, PROMPT_DECOMPOSE = "reasoning_generate.v1", "reasoning_decompose.v1"
MAX_TEXT = 4000

_STRINGS = {"type": "array", "items": {"type": "string"}}
DECOMPOSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["claims"],
    "properties": {"claims": {**_STRINGS, "maxItems": 20}},
}
GENERATE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["claims", "missing_information"],
    "properties": {
        "claims": {
            "type": "array",
            "maxItems": 20,
            "items": {
                "type": "object",
                "required": ["text", "observation_ids", "citations"],
                "properties": {
                    "text": {"type": "string", "minLength": 1},
                    "observation_ids": _STRINGS,
                    "citations": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "required": ["chunk_id", "quote"],
                            "properties": {
                                "chunk_id": {"type": "string"},
                                "quote": {"type": "string"},
                            },
                        },
                    },
                },
            },
        },
        "missing_information": _STRINGS,
    },
}
_QUALIFIER = re.compile(
    r"\b(?:not|no|never|without|cannot|neither|nor|unlikely|less|more|only|may|might)\b|n't", re.I
)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]{3,}", text.casefold()))


class ReasoningEngine(BaseEngine):
    engine_id = "E15"

    def operations(self) -> dict[str, Operation]:
        return {
            "decompose_claim": self.decompose_claim,
            "generate_candidates": self.generate_candidates,
        }

    def decompose_claim(self, request: EngineRequest) -> Outcome:
        text = request.payload.get("text")
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
            raise InputValidationError(f"payload.text must be 1 to {MAX_TEXT} characters")
        response = self._complete(request, PROMPT_DECOMPOSE, {"text": text}, DECOMPOSE_SCHEMA)
        source_words, numbers = _words(text), set(_NUMBER.findall(text))
        parts = [p.strip() for p in response.data["claims"]]
        original = Counter(q.lower() for q in _QUALIFIER.findall(text))
        kept = Counter(q.lower() for p in parts for q in _QUALIFIER.findall(p))
        if original - kept or set(kept) - set(original):
            raise EngineFailure(
                ErrorCode.MODEL_OUTPUT_INVALID, "Decomposition changed a negation or qualifier."
            )
        claims = []
        for part in parts:
            words = _words(part)
            faithful = (
                part
                and set(_NUMBER.findall(part)) <= numbers
                and len(words & source_words) >= 0.7 * len(words)
            )
            if not faithful:
                raise EngineFailure(
                    ErrorCode.MODEL_OUTPUT_INVALID, "Decomposition added content to the statement."
                )
            claims.append(self._claim(request, part, "USER_SUBMITTED", [], []))
        if not claims:
            raise abstain(ErrorCode.VALIDATION_FAILED, "The text holds no checkable claim.")
        return self._outcome(response, {"claims": [dump(c) for c in claims]}, [])

    def generate_candidates(self, request: EngineRequest) -> Outcome:
        question = request.payload.get("question")
        if not isinstance(question, str) or not question.strip() or len(question) > MAX_TEXT:
            raise InputValidationError(f"payload.question must be 1 to {MAX_TEXT} characters")
        observations = many(request, "observations", ClinicalObservation)
        if any(o.execution_mode.value != "LIVE" for o in observations):
            raise InputValidationError("only LIVE observations can ground a claim")
        chunk_ids = items(request, "chunk_ids")
        if not chunk_ids:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "No evidence was supplied.")
        chunks = {str(i): self._chunk(i) for i in chunk_ids}
        # A value that could not be read supports nothing.
        observations = [o for o in observations if o.readability.value != "UNREADABLE"]
        by_id = {str(o.id): o for o in observations}
        data = {
            "question": question,
            "observations": [
                {
                    "id": str(o.id),
                    "label": o.label,
                    "assertion": o.assertion.value,
                    "quantity": dump(o.quantity) if o.quantity else None,
                    "text_value": o.text_value,
                }
                for o in observations
            ],
            "passages": [{"id": i, "text": c.text} for i, c in chunks.items()],
        }
        response = self._complete(request, PROMPT_GENERATE, data, GENERATE_SCHEMA)
        claims: list[ClinicalClaim] = []
        dropped_claims = dropped_citations = 0
        for item in response.data["claims"]:
            citations = []
            for cited in item["citations"]:
                chunk = chunks.get(cited["chunk_id"])
                quote = " ".join(cited["quote"].split())
                if chunk is None or not quote or quote not in " ".join(chunk.text.split()):
                    dropped_citations += 1
                    continue
                citations.append(self._citation(request, chunk, cited["quote"]))
            used = [i for i in dict.fromkeys(item["observation_ids"]) if i in by_id]
            text = item["text"].strip()
            if not text or not (citations or used) or ADVICE.search(text):
                dropped_claims += 1
                continue
            claims.append(self._claim(request, text, "GENERATED", citations, used))
        notes = [
            limitation("MISSING_INFORMATION", m)
            for m in response.data["missing_information"]
            if m.strip()
        ]
        if dropped_citations:
            notes.append(
                limitation("CITATIONS_DROPPED", f"{dropped_citations} unverifiable citation(s).")
            )
        if dropped_claims:
            notes.append(
                limitation("CLAIMS_DROPPED", f"{dropped_claims} ungrounded or advisory claim(s).")
            )
        if not claims:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "No grounded claim could be produced.")
        outcome = self._outcome(
            response,
            {
                "claims": [dump(c) for c in claims],
                "generator_run_id": str(request.id),
                "prompt_version": PROMPT_GENERATE,
            },
            notes,
        )
        outcome.citations = [c for claim in claims for c in claim.citations]
        return outcome

    def _complete(
        self,
        request: EngineRequest,
        prompt: str,
        data: dict[str, Any],
        schema: dict[str, Any],
    ) -> LLMResponse:
        provider = self.services.generator
        if provider is None:
            raise unavailable(ErrorCode.MODEL_UNAVAILABLE, "No generator provider is configured.")
        if refusal := external_refusal(provider, request, self.services):
            raise EngineFailure(ErrorCode.FORBIDDEN, refusal, EngineRunStatus.UNAVAILABLE)
        try:
            response = provider.complete_json(
                load(prompt), data_block(data), schema, timeout_s=request.timeout_ms / 1000
            )
        except ProviderError as exc:
            raise EngineFailure(exc.code, exc.message, retryable=exc.retryable) from exc
        if not Draft202012Validator(schema).is_valid(response.data):
            raise EngineFailure(
                ErrorCode.MODEL_OUTPUT_INVALID, "The generator output was malformed."
            )
        return response

    def _chunk(self, chunk_id: Any) -> EvidenceChunk:
        if self.services.evidence is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No evidence store is configured.")
        chunk = next(
            (c for c in self.services.evidence.chunks() if str(c.id) == str(chunk_id)), None
        )
        if chunk is None:
            raise InputValidationError("unknown evidence chunk id")
        return chunk

    def _citation(self, request: EngineRequest, chunk: EvidenceChunk, quote: str) -> Citation:
        return record(
            Citation,
            request,
            self.engine_id,
            self.version,
            parents=[chunk.id],
            evidence_source_id=str(chunk.evidence_source_id),
            evidence_chunk_id=str(chunk.id),
            quoted_text=quote,
            integrity_status="UNCHECKED",
            stance="UNASSESSED",
        )

    def _claim(
        self,
        request: EngineRequest,
        text: str,
        origin: str,
        citations: list[Citation],
        observation_ids: list[str],
    ) -> ClinicalClaim:
        return record(
            ClinicalClaim,
            request,
            self.engine_id,
            self.version,
            id=stable_id(request.id, origin, text),
            text=text,
            origin=origin,
            parent_claim_id=None,
            citations=[dump(c) for c in citations],
            observation_ids=observation_ids,
            verification_status="UNVERIFIED",
            verification_result_id=None,
            execution_mode="LIVE",
            limitations=[],
            requires_review=True,
        )

    def _outcome(self, response: LLMResponse, output: dict[str, Any], notes: list[Any]) -> Outcome:
        model = ModelReference(
            model_id=response.model,
            version=response.model,
            checksum_sha256=None,
            provider=response.provider,
        )
        if not response.cost_usd:
            notes = [
                *notes,
                limitation("COST_NOT_PRICED", "No price is configured for this model."),
            ]
        output["generator_model"] = model.model_dump(mode="json")
        return Outcome(
            output=output,
            limitations=notes,
            model=model,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cost_usd=response.cost_usd,
        )
