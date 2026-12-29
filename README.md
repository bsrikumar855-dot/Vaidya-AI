# Vaidya AI

**Intelligence backed by evidence.**

An evidence-first, multimodal clinical intelligence platform for research and education. It is designed to turn medical documents, images, claims and literature into structured, source-linked findings that are independently verified and reviewed by a person.

> **Not a medical device.** Vaidya AI is not clinically validated and must not be used for diagnosis or treatment. Use only synthetic or appropriately licensed de-identified data.

## Status: Phase 0, foundation

| Works today | Does not exist yet |
| --- | --- |
| Shared contracts with generated Python and TypeScript types | Sign-in, workspaces, cases, uploads |
| API liveness, readiness and capabilities | Any of the 24 engines or 8 agents |
| Frontend shell for all 18 routes, showing real availability | Any medical model or inference |
| Docker Compose infrastructure, CI, documentation | Retrieval, verification, review, reports |

Every unbuilt capability says so in the API and the interface. Details: [IMPLEMENTATION_STATUS.md](docs/development/IMPLEMENTATION_STATUS.md).

## Quick start

Needs [uv](https://docs.astral.sh/uv/), Node.js 22 and Docker with Compose. No GPU or paid API keys.

```bash
make setup
```

```bash
make dev
```

Open http://localhost:3000. The API is on http://localhost:8000/api/v1/docs. Without Make, use `python scripts/dev.py setup` and `python scripts/dev.py dev`.

`make test` runs the tests, `make validate` checks contracts, documentation and configuration, `make help` lists the rest.

## Where to look

| | |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Rules for every coding assistant and contributor |
| [Project context](docs/handoff/PROJECT_CONTEXT.md) | Decisions, vocabulary and canonical sources |
| [Documentation index](docs/handoff/CONTEXT_INDEX.md) | Every document |
| [System architecture](docs/architecture/SYSTEM_ARCHITECTURE.md) | Components and boundaries |
| [Backlog](docs/development/MASTER_BACKLOG.md) | What comes next, and who owns it |

```text
frontend/        Next.js application            packages/       shared contracts, API client, design system
backend/         FastAPI platform API           knowledge/      evidence source registry
intelligence/    engines, agents, registries    evaluation/     evaluation plans
model-service/   isolated inference worker      infrastructure/ deployment and services
```

## Licence

No licence has been chosen yet, so no usage rights are granted. See [BLOCKERS.md](docs/development/BLOCKERS.md).
