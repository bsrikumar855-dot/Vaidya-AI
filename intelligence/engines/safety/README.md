<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E22 Safety Policy Engine

Apply the deterministic SAFE rules to every result before a person sees it.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | SAFE-01, SAFE-02, SAFE-03, SAFE-04, SAFE-05, SAFE-06, SAFE-07, SAFE-08, SAFE-09, SAFE-10, SAFE-11, SAFE-12 |
| Input | `EngineRequest` referring to `ClinicalClaim`, `ClinicalObservation`, `VerificationResult`, `Contradiction` |
| Output | `EngineResult` carrying `SafetyDecision` |
| Dependencies | none |
| Models | none (deterministic) |

## Operations

- `evaluate`: Return a SafetyDecision for a set of objects.

## Responsibilities

- Rule evaluation
- Versioned policy
- Decision record naming triggered rules

## Not responsible for

- Clinical approval
- Any model call
- Authorization (platform; the rule is only recorded here)

## Workflow

1. Load policy version
2. Evaluate all rules
3. Take the most restrictive outcome
4. Emit decision

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Policy cannot be loaded or a rule errors | `SAFETY_BLOCKED` | - | BLOCK; fails closed. |
| Input violates its contract | `VALIDATION_FAILED` | - | BLOCK. |

## Ready when

- Policy file valid
- One test per rule passes

## Security

- Policy changes need code review by both divisions

## Safety

- No override parameter exists
- ALLOW_FOR_REVIEW is the most permissive decision

## Metrics

- Rule test coverage (must be 12 of 12)
- Bypass count in adversarial tests (must be zero)

## Acceptance criteria

- Each SAFE rule has a passing positive and negative test
- Agents cannot reach the policy object

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
