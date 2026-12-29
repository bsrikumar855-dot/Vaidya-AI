# ADR-0002: Isolated inference workers

## Status

Accepted on 2026-12-29.

## Context

Medical imaging models bring PyTorch, large weights, GPU needs and untrusted file parsers.

## Decision

Heavy inference runs in `model-service`, a separate process with no internet egress, called over internal HTTP by the `intelligence` package. It holds no database credentials.

## Alternatives

- In-process inference in the Celery worker: every worker would carry CUDA and weights.
- Managed inference provider: sends images outside and hides model provenance.

## Rationale

Isolation contains crashes and dependencies and gives one place to enforce checksums (SEC-11).

## Consequences

- One extra network hop and contract.
- In Phase 0 the service exists only to refuse with `MODEL_UNAVAILABLE`.

## Review conditions

Transfer cost dominates inference, or a serving framework is needed for throughput.
