# Orchestration (E13)

`graph/` drives the workflows with LangGraph and checkpoints and resumes them; `workflows/` defines
them; `state/advance()` moves a `WorkflowState` through the shared state machine.

| Directory | Content |
| --- | --- |
| `graph/` | Runner, safety gate call, checkpoint sealing and validation |
| `state/` | State transitions |
| `routing/` | Planned: conditional edges |
| `checkpoints/` | [Checkpoint behaviour](checkpoints/README.md) |
| `workflows/` | One definition per workflow in [WORKFLOWS.md](../../docs/architecture/WORKFLOWS.md) |

Design: [AGENT_ORCHESTRATION.md](../../docs/intelligence/AGENT_ORCHESTRATION.md).
