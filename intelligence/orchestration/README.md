# Orchestration (E13)

Only `state/` has code: `advance()` moves a `WorkflowState` through the shared state machine and rejects illegal transitions.

| Directory | Planned content |
| --- | --- |
| `graph/` | LangGraph graph construction and the mandatory-step check |
| `state/` | State transitions (exists) |
| `routing/` | Conditional edges: continue, abstain, fail |
| `checkpoints/` | PostgreSQL checkpoint store, resume and cancel |
| `workflows/` | One definition per workflow in [WORKFLOWS.md](../../docs/architecture/WORKFLOWS.md) |

LangGraph is proposed and not installed. Design: [AGENT_ORCHESTRATION.md](../../docs/intelligence/AGENT_ORCHESTRATION.md).
