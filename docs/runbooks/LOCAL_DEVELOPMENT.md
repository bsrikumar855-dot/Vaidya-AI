# Runbook: Local Development

Covers what exists in Phase 0: frontend shell, backend health and capability endpoints, and development infrastructure. Targets are defined in the root `Makefile`; without Make, use the equivalents in the [README](../../README.md).

```bash
make setup
```

```bash
make dev
```

```bash
make health
```

## Reading health

| Response | Meaning | Action |
| --- | --- | --- |
| `/api/v1/health/live` 200 | Process is running | None |
| `/api/v1/health/ready` 503 | A required dependency failed its check | Read the named check, then the table below |
| `/api/v1/capabilities` lists everything as `available: false` | Correct in Phase 0 | None. It is not an outage |

## Common problems

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| Port already in use | Another local PostgreSQL, Redis or dev server | Stop it, or change the port in `.env` |
| Database authentication fails after changing `.env` | The volume keeps the first password | Restore the old value, or recreate the volume (**deletes local data**) |
| Frontend says the backend is unreachable | Backend stopped or wrong internal URL | Check liveness, then the URL in `.env` |
| "Stale generated contracts" | A schema changed without regeneration | `make generate`, commit the output |
| Import errors after switching branch | Old environment | `make setup` |

Use synthetic data only, including on your own machine.
