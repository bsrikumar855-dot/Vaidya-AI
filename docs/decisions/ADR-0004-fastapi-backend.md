# ADR-0004: FastAPI backend

## Status

Accepted on 2026-12-29.

## Context

Intelligence code is Python and contracts are JSON Schema.

## Decision

FastAPI with Pydantic 2, SQLAlchemy 2.1 and Alembic, serving `/api/v1`.

## Alternatives

- Django: strong admin and ORM, weaker fit for schema-first async APIs.
- Node.js: would split contracts and add a bridge to Python.

## Rationale

One language across API, worker and engines, with OpenAPI generated from code.

## Consequences

- Authentication, permissions and administration must be built.
- Runtime routes are tested against `docs/api/openapi.yaml`.

## Review conditions

The framework blocks a required capability.
