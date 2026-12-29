<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E12 Citation Integrity Engine

Prove deterministically that each citation points to a real passage containing the quoted text.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0702, SAFE-05 |
| Input | `EngineRequest` referring to `Citation`, `EvidenceChunk` |
| Output | `EngineResult` carrying `Citation` |
| Dependencies | E08, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `check_citations`: Existence, verbatim match, hash and retraction checks.

## Responsibilities

- Chunk and source existence
- Verbatim quote match after whitespace normalization
- Hash verification
- Retraction check

## Not responsible for

- Semantic support (E19)
- Repairing citations

## Workflow

1. Resolve chunk
2. Verify hash
3. Match quote
4. Check source status
5. Set integrity_status

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Chunk unknown or quote not verbatim | `CITATION_INVALID` | SAFE-05 | Mark INVALID and reject the dependent claim. |

## Ready when

- Evidence tables populated

## Security

- Deterministic code only; no model involved

## Safety

- Never replaces an invalid citation with a similar one

## Metrics

- Fabricated-citation detection rate (must be 100% on the seeded set)
- False rejection rate

## Acceptance criteria

- Every seeded fabricated or altered quote is rejected

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
