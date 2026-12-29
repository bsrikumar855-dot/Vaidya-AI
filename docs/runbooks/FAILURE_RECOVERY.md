# Runbook: Failure Recovery

Only the services in the development Compose file exist. Worker, job and model recovery will be added with those components.

| Failure | Effect today | Recovery | Data risk |
| --- | --- | --- | --- |
| PostgreSQL down | Readiness 503, liveness still 200 | Restart the service, check its logs, confirm readiness | None if the volume is intact |
| Redis down | Readiness reports it | Restart | None today; it is a queue and cache, never authoritative |
| Qdrant down or corrupt | Readiness reports it | Restart, or delete the volume and re-index | None: indexes are rebuildable |
| Object storage down | Readiness reports it | Restart | Losing the volume loses uploaded files; none exist yet |
| Migration failed | Schema behind the code | Read the error, fix forward with a new migration; never edit an applied one | Back up before manual repair |
| Backend fails at start | Process exits with a configuration error naming the setting | Correct `.env` | None |

## Resetting a development machine

Removing Compose volumes deletes all local data. Confirm the context is your own machine before you run it.

## Before any shared deployment

Not done yet, and required: automated encrypted backups, a tested restore with measured time and data loss, tombstone replay ([retention rules](../security/DATA_RETENTION.md)), alerts on readiness.
