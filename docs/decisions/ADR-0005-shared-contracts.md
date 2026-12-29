# ADR-0005: Canonical JSON Schema contracts

## Status

Accepted on 2026-12-29.

## Context

Two divisions and two languages must not hold differing definitions.

## Decision

JSON Schema 2020-12 under `packages/shared-contracts/schemas/v1` is canonical. Pydantic models and TypeScript types are generated, and CI rejects stale output. Cross-field safety rules are `if/then` clauses enforced by `validate()` at each boundary.

## Alternatives

- Pydantic first, exporting schemas: Python-centric and hides conditional rules.
- Protobuf: poor fit for browser JSON and nullable clinical fields.
- Handwritten types on both sides: drift.

## Rationale

Language-neutral, and the same valid and invalid examples run in Python and TypeScript.

## Consequences

- Generated types do not express conditional rules, so boundaries must validate.
- A major change needs a `v2` directory.

## Review conditions

Generators cannot represent a required construct, or validation cost becomes measurable.
