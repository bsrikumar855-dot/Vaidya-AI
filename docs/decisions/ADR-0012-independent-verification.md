# ADR-0012: Independent verification

## Status

Accepted on 2026-12-29.

## Context

A generator grading its own output repeats its own mistakes.

## Decision

A separate run (E19, A06) assesses each claim, sees the claim and evidence but not the generator's reasoning, and records a different `verifier_run_id`. A different model family is preferred; using the same one must be disclosed as a limitation. No verifier means no verified status (SAFE-07).

## Alternatives

- Self-critique in the same context: correlated errors.
- Human review only: hides machine-detectable faults.

## Rationale

Separation of inputs and runs is testable, even where models are shared.

## Consequences

- Higher cost and latency.
- The schema requires a verifier run for a supported verdict; inequality with the generator run must be checked in code.

## Review conditions

Evaluation shows verification does not reduce unsupported claims.
