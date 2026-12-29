# ADR-0001: Modular monolith

## Status

Accepted on 2026-12-29.

## Context

Two coding systems build a product with 12 modules and 24 logical engines, with no operations team and no measured load.

## Decision

One repository and one backend codebase with enforced module boundaries. Engines are modules of the `intelligence` package, not services. No Kubernetes.

## Alternatives

- Service per engine: 24 deployments and network contracts before any behaviour exists.
- Unstructured monolith: divisions would collide.

## Rationale

Boundaries that matter now are ownership and contracts; processes can be split later along them.

## Consequences

- Import rules in [DEPENDENCY_MAP.md](../architecture/DEPENDENCY_MAP.md) must be respected.
- API and worker share a release.
- A memory-hungry engine affects its worker until moved to its own queue.

## Review conditions

An engine needs different hardware, scaling or dependencies that cannot co-install.
