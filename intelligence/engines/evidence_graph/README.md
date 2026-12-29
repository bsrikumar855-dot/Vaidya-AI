<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E11 Evidence Graph Engine

Build and query the graph that links artifacts, observations, claims, citations and contradictions.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1001 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalClaim`, `Citation`, `Contradiction` |
| Output | `EngineResult` carrying `EngineResult` |
| Dependencies | E16, E18, E19, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `build_graph`: Create nodes and typed edges for a case.
- `trace_lineage`: Path from a finding to its sources.

## Responsibilities

- Node and edge creation from contract references
- Lineage queries
- Graph versioning per workflow run

## Not responsible for

- Inferring new clinical relationships
- Rendering (platform)

## Workflow

1. Collect objects by id
2. Create nodes
3. Create edges from explicit references
4. Validate no dangling edge
5. Persist version

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Referenced object missing | `NOT_FOUND` | - | Fail the build; no dangling edge is stored. |

## Ready when

- Graph tables migrated

## Security

- All queries workspace-scoped

## Safety

- Contradiction edges are always included in query output

## Metrics

- Lineage completeness
- Query p95 at the reference graph size

## Acceptance criteria

- Every finding reaches at least one artifact or evidence chunk
- Rebuild from the same inputs is identical

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
