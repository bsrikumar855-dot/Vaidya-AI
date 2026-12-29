<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E19 Independent Verification Engine

Assess each candidate claim against its evidence without access to the generator's reasoning.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0602, FR-0603, SAFE-07 |
| Input | `EngineRequest` referring to `ClinicalClaim`, `EvidenceChunk` |
| Output | `EngineResult` carrying `VerificationResult` |
| Dependencies | E09, E10, E12, E14, LLM provider or local NLI model |
| Models | nli-entailment, Configured LLM distinct from the generator |

## Operations

- `verify_claim`: Entailment verdict with citations.

## Responsibilities

- Independent evidence retrieval
- Entailment assessment
- Verdict with supporting and contradicting citations

## Not responsible for

- Generating or editing claims
- Clinical approval

## Workflow

1. Receive claim text and ids only
2. Retrieve independently
3. Check citations
4. Assess entailment
5. Emit verdict

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Verifier unavailable | `VERIFIER_UNAVAILABLE` | SAFE-07 | Verdict VERIFIER_UNAVAILABLE; claim stays UNVERIFIED. |
| Evidence missing | `EVIDENCE_NOT_FOUND` | SAFE-04 | INSUFFICIENT_EVIDENCE. |
| Verifier and generator run are the same | `VALIDATION_FAILED` | - | Refuse to run. |

## Ready when

- Verifier model differs from generator model
- Entailment evaluation recorded

## Security

- Generator rationale is never included in the verifier prompt

## Safety

- SUPPORTED means supported by cited passages and not medically true

## Metrics

- Macro F1 over verdicts
- False-support rate (primary)
- Agreement with human labels

## Acceptance criteria

- Unrelated evidence never yields SUPPORTED on the seeded set
- Disabling the verifier leaves every claim UNVERIFIED

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
