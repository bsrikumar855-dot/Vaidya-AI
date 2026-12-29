# ADR-0011: Evidence-first reasoning

## Status

Accepted on 2026-12-29.

## Context

Language models produce fluent unsupported statements.

## Decision

Reasoning receives observations and retrieved passages and may state only what cites them. Citations must quote the chunk verbatim. No evidence means abstention (SAFE-04, SAFE-05).

## Alternatives

- Generate, then search for support: invites rationalisation.
- Model knowledge with a disclaimer: untraceable.

## Rationale

Traceability is the product's central claim.

## Consequences

- More abstentions and lower apparent coverage.
- Retrieval quality bounds answer quality.
- Encoded in contracts; no reasoning is implemented.

## Review conditions

Evaluation shows verbatim matching rejects valid citations because of text normalisation.
