# ADR-0013: Deterministic safety enforcement

## Status

Accepted on 2026-12-29.

## Context

Safety must not depend on a model's mood or a prompt injection.

## Decision

E22 is plain code evaluating SAFE-01 to SAFE-12 on structured inputs, returning a versioned `SafetyDecision`. Agents cannot skip or edit it, and it fails closed.

## Alternatives

- LLM safety judge: probabilistic and injectable; allowed only as an added signal that can tighten.
- Rules in prompts: unenforceable.

## Rationale

Testable, reproducible and auditable.

## Consequences

- Rules catch only structured conditions.
- Every rule needs a regression test before its capability is enabled.

## Review conditions

A new modality or hazard needs a rule.
