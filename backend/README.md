# Backend

FastAPI platform API. Owner: Codex. Status: SCAFFOLDED, with three working endpoints.

| Endpoint | Behaviour |
| --- | --- |
| `GET /api/v1/health/live` | 200 while the process runs; checks nothing else |
| `GET /api/v1/health/ready` | 200 when PostgreSQL (reachable and at the current migration) and Redis are up, otherwise 503; Qdrant, object storage and the model service are reported but optional |
| `GET /api/v1/capabilities` | Status of every module, engine, agent and model, read from the registries |

Everything else in [openapi.yaml](../docs/api/openapi.yaml) is planned and returns 404. There is no authentication yet, so do not add endpoints that return user or case data before `app/core/security` exists.

| Path | Purpose |
| --- | --- |
| `app/api/v1/` | Routers. Thin: validate, call a service, return |
| `app/services/` | Use cases |
| `app/domain/` | Platform domain rules with no framework imports |
| `app/database/`, `migrations/` | SQLAlchemy models and Alembic migrations |
| `app/core/` | Errors, logging and correlation ids; planned security, events, policies |
| `app/schemas/` | Platform-only response models. Shared types come from `vaidya_contracts` |

Settings are environment variables defined in `app/config/settings.py`; see `.env.example`.

```bash
uv run uvicorn app.main:app --app-dir backend --reload
```
