# Repository Structure

The layout follows the [Phase 0 brief](../product/source/PHASE_0_MASTER_BRIEF.md), section 16. Owners: [OWNERSHIP_MATRIX.md](../development/OWNERSHIP_MATRIX.md).

| Path | Import or package name | Contents |
| --- | --- | --- |
| `frontend/` | npm workspace | Next.js application |
| `backend/app/` | `app` (`vaidya-backend`) | FastAPI application, migrations, Celery tasks later |
| `intelligence/` | `intelligence` (`vaidya-intelligence`) | Protocol, registries, engines, agents, providers |
| `model-service/` | `model_service` (`vaidya-model-service`) | Isolated inference process and manifests |
| `packages/shared-contracts/` | `vaidya_contracts`, `@vaidya/shared-contracts` | Canonical schemas and generated types |
| `packages/api-client/`, `packages/design-system/` | `@vaidya/api-client`, `@vaidya/design-system` | Typed client for the three implemented endpoints; design tokens |
| `knowledge/`, `datasets/`, `evaluation/` | — | Source registry, dataset manifests, evaluation suites |
| `infrastructure/`, `scripts/` | — | Container, monitoring and developer tooling |
| `tests/` | — | Cross-division tests |
| `docs/` | — | Canonical documentation |

## Deviations from the brief

1. **Root `pyproject.toml`, `uv.lock`, `package.json`, `package-lock.json`.** Two workspaces give one lock per ecosystem and one tool configuration ([ADR-0020](../decisions/ADR-0020-workspace-tooling.md)).
2. **`model-service` imports as `model_service`.** Its `pyproject.toml` maps the directory, since a hyphen is not valid in a module name. `intelligence/` is mapped the same way.
3. **Planned directories hold a README, not empty packages.** A module gains `__init__.py` when it gains code.
4. **Machine-readable registers in YAML** (requirements, backlog, engines, agents, models) are canonical, with Markdown generated from them.

## Placement rules

- Code needed by both divisions goes into `packages/shared-contracts` only if it is a contract. There is no generic `utils` package.
- Unit tests live beside their package; anything spanning two packages goes in `tests/`.
- Prompts live in `intelligence/prompts`, versioned; never inline in agent code.
- Weights, datasets and patient-like files are never committed; only manifests are.
