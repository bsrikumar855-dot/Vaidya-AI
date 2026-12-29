# ADR-0008: Asynchronous job execution

## Status

Proposed on 2026-12-29; awaiting validation.

## Context

OCR, inference and multi-agent runs exceed HTTP timeouts.

## Decision

Submission returns 202 with a job id. Celery on Redis executes; PostgreSQL holds job state; progress streams by Server-Sent Events. Messages carry only the job id.

## Alternatives

- FastAPI background tasks: lost on restart.
- PostgreSQL-backed queue: attractive, less mature tooling for routing.
- Temporal: durable workflows at higher operational cost.
- WebSockets: bidirectional channel not needed.

## Rationale

Familiar tooling with per-queue workers; keeping state in PostgreSQL makes Redis disposable.

## Consequences

- Delivery is at least once, so tasks must be idempotent.
- Cancellation is cooperative.
- The state machine and contracts exist; no worker is implemented.

## Review conditions

The first job slice is built: confirm crash recovery (NFR-04), then accept or replace.
