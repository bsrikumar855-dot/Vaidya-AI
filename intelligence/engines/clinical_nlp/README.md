<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E04 Clinical NLP Engine

Extract clinical entities and their assertion status from document text.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0403 |
| Input | `EngineRequest` referring to `Artifact`, `ClinicalObservation` |
| Output | `EngineResult` carrying `ClinicalEntity` |
| Dependencies | E03 |
| Models | clinical-ner |

## Operations

- `extract_entities`: Entities with spans.
- `assert_status`: Negation, uncertainty, temporality and experiencer.

## Responsibilities

- Section detection
- Entity recognition
- Negation and uncertainty
- Family and historical context

## Not responsible for

- Code mapping (E05)
- Diagnosis or inference beyond the text

## Workflow

1. Segment sections and sentences
2. Recognize entities
3. Apply context rules
4. Attach source span

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| NER model missing | `MODEL_UNAVAILABLE` | SAFE-01 | Return UNAVAILABLE; no regex substitute presented as NER. |
| Text is not in a supported language | `VALIDATION_FAILED` | - | Reject; multilingual support is FR-1305. |

## Ready when

- Model or rule-set version pinned
- Assertion rules evaluated

## Security

- Note text never logged

## Safety

- Assertion UNKNOWN is preferred to a guessed PRESENT

## Metrics

- Entity F1 by type
- Negation F1
- Uncertainty F1

## Acceptance criteria

- Negated synthetic findings are never emitted as PRESENT in the regression set
- Every entity span matches its source text

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
