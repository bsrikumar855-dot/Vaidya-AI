<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E13 Multi-Agent Orchestration Engine

Execute workflow graphs across engines and agents with checkpoints, budgets and cancellation.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1301, FR-1102, NFR-04, SAFE-10 |
| Input | `EngineRequest` referring to `AnalysisRequest`, `WorkflowState` |
| Output | `EngineResult` carrying `WorkflowRun`, `WorkflowState` |
| Dependencies | E22, E24, Redis, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `start`: Start a workflow run.
- `resume`: Resume from the last checkpoint.
- `cancel`: Stop at the next safe point.

## Responsibilities

- Step scheduling
- Checkpointing
- Budget accounting
- JobEvent emission
- Mandatory safety and verification steps

## Not responsible for

- Clinical content
- Choosing models (E14)
- HTTP and queues (platform)

## Workflow

1. Load graph for workflow id
2. Validate plan against the mandatory steps
3. Run steps and checkpoint
4. Apply transitions from the shared state machine
5. Finish in a terminal or review state

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Budget exhausted | `BUDGET_EXCEEDED` | SAFE-10 | Stop, keep the checkpoint, end FAILED or ABSTAINED. |
| Illegal state change requested | `INVALID_STATE_TRANSITION` | - | Refuse and log. |
| Step exceeds its deadline | `TIMEOUT` | - | Retry within policy, then fail. |

## Ready when

- Checkpoint store reachable
- Workflow graph version registered

## Security

- Agents receive only their allow-listed tools

## Safety

- A plan that skips verification or the safety gate is invalid
- Verifier run id must differ from generator run id

## Metrics

- Resume success after worker kill
- Budget overrun (must be zero beyond one step)
- Orphaned job count

## Acceptance criteria

- Killing a worker mid-run ends in resume or an explicit FAILED state
- Cancelled jobs start no new steps

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
