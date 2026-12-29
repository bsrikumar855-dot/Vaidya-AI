# ADR-0020: uv and npm workspaces at the root

## Status

Accepted on 2026-12-29.

## Context

Four Python distributions and several JavaScript packages depend on each other. The brief's tree has no root manifests.

## Decision

Add a root `pyproject.toml` (uv workspace, shared Ruff, mypy and pytest settings) and root `package.json` (npm workspaces), each with one lock file.

## Alternatives

- Independent environments per package: version drift and path hacks.
- Poetry: no workspace support comparable to uv.
- pnpm or Turborepo: another tool without present need.

## Rationale

One command sets up each ecosystem and versions agree.

## Consequences

- A deviation from the specified tree, recorded in [REPOSITORY_STRUCTURE.md](../architecture/REPOSITORY_STRUCTURE.md).
- Packages with conflicting requirements cannot share the workspace; heavy ML dependencies may need their own lock.

## Review conditions

A model or NLP dependency cannot co-resolve, or JavaScript builds become slow.
