# Intelligence

Python package `intelligence`: 24 engines, eight runtime agents and their orchestration. Owner: Claude Code. Status: `SCAFFOLDED`. Interfaces and registries work; every engine and agent answers that it is not implemented.

| Path | Holds |
| --- | --- |
| [registry](registry/README.md) | Canonical engine and agent specifications, model lookup |
| [contracts](contracts/README.md) | Engine lifecycle, not-implemented adapters |
| [orchestration](orchestration/README.md) | Workflow graphs, state, routing, checkpoints |
| [providers](providers/README.md) | Adapters for LLMs, embeddings, literature and storage |
| [prompts](prompts/README.md) | Versioned prompts |
| `engines/`, `agents/` | One directory per component, README generated from the registry |

The package must not import from `backend/` or make HTTP requests to it. The backend calls the package. Heavy inference is requested from `model-service/`.

```bash
uv run pytest intelligence/tests
```

Read [AI_ARCHITECTURE.md](../docs/intelligence/AI_ARCHITECTURE.md) before changing anything here.
