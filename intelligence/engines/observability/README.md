<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E24 Observability Engine

Record traces, cost and version provenance of every AI step without clinical content.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1101, NFR-05 |
| Input | `EngineRequest` referring to `ModelRun`, `AgentRun`, `WorkflowRun` |
| Output | `EngineResult` carrying `EngineResult` |
| Dependencies | OpenTelemetry collector, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `record_run`: Persist run metadata.
- `export_trace`: Send spans to OpenTelemetry.

## Responsibilities

- Span creation
- Token and cost accounting
- Attribute allow-list
- Correlation id propagation

## Not responsible for

- Audit log (platform)
- Storing prompts or outputs by default

## Workflow

1. Start span
2. Filter attributes
3. Record usage
4. Export asynchronously

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Exporter down | `DEPENDENCY_UNAVAILABLE` | - | Clinical workflow continues; drop is counted and reported. |

## Ready when

- Attribute allow-list configured

## Security

- Allow-list rather than block-list for attributes
- Langfuse only with content capture off

## Safety

- Missing trace never upgrades a result

## Metrics

- Trace coverage per run
- Content-leak test failures (must be zero)

## Acceptance criteria

- Seeded synthetic identifiers never appear in exported spans
- Every run has a cost and duration

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
