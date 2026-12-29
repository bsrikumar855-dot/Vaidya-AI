# ADR-0016: Synthetic and de-identified development data

## Status

Accepted on 2026-12-29.

## Context

The repository is public and nothing is approved for real patient data.

## Decision

Only synthetic or appropriately licensed de-identified data may be used. Each dataset has a manifest; files are not committed unless synthetic. `UNCLASSIFIED` artifacts never reach external providers.

## Alternatives

- Real data under agreement: no legal or security basis yet.

## Rationale

Removes the largest avoidable harm.

## Consequences

- Results will not generalise, and evaluations must say so.
- Dataset licences can restrict commercial use.

## Review conditions

The owner establishes a governance process for real data.
