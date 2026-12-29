# ADR-0009: LangGraph for orchestration

## Status

Proposed on 2026-12-29; awaiting validation.

## Context

Agent workflows need branching, checkpoints, budgets and resume (FR-1301).

## Decision

Use LangGraph inside E13 behind our own `WorkflowState` contract. LangGraph types do not cross the package boundary.

## Alternatives

- Plain Python state machine: fewer dependencies, and the fallback.
- Temporal: overlaps with Celery.
- Agent frameworks with autonomous delegation: too little control over allowed transitions.

## Rationale

Explicit graphs suit a fixed pipeline with conditional steps.

## Consequences

- Two notions of state must be mapped.
- Metadata shows Python 3.11 support; integration is untested.

## Review conditions

A spike must show checkpoint, resume after a killed worker, and budget stop. If the mapping costs more than a small state machine, use the latter.
