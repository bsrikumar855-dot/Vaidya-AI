# Migration Strategy

Alembic is the only way to change the schema. Configuration: `backend/alembic.ini`; revisions: `backend/migrations/versions/`. Codex owns migrations ([OWNERSHIP_MATRIX.md](../development/OWNERSHIP_MATRIX.md)); the intelligence division requests tables through a backlog task and never ships its own.

## Commands

Run from `backend/`. `DATABASE_URL` must be set to an owner role, in the form `postgresql+psycopg://user:password@host:port/database`.

```bash
uv run alembic upgrade head
```

```bash
uv run alembic revision --autogenerate --rev-id 0002 -m "cases and artifacts"
```

Tests drop and rebuild the `public` schema, so point them at a disposable database:

```bash
TEST_DATABASE_URL=postgresql+psycopg://postgres:test@localhost:55432/postgres uv run pytest backend/tests/test_migrations.py
```

## Rules

1. Change the SQLAlchemy model and the migration in the same commit. `alembic check` runs in the tests and fails on drift. It does not see triggers, policies, grants or check-constraint text; review those by hand and test them.
2. Use sequential revision ids (`0002`, `0003`) and one head. On a conflict between branches, the later merge renumbers its unmerged revision.
3. Update `SCHEMA_REVISION` in `backend/app/database/engine.py`. A test enforces it, and readiness reports not ready when the database differs.
4. Never edit a revision that has been merged to the shared baseline.
5. Every new tenant table includes, in its creating migration: `UNIQUE (workspace_id, id)`, composite foreign keys, grants to `vaidya_app`, row-level security policies and a non-owner isolation test.
6. Every revision has a tested downgrade. Downgrades that would lose data are for development only; production rolls forward.

## Changing a live schema

Use expand, migrate, contract across separate releases: add nullable or defaulted structures, deploy code that writes both, backfill in batches, switch reads, then remove the old structure. Because readiness demands an exact revision, a rolling deployment needs a compatibility range; until that exists, migrations run with a short stop of API and workers.

- Build indexes on populated tables with `CREATE INDEX CONCURRENTLY` in an autocommit block.
- Add foreign keys and checks as `NOT VALID`, then validate separately.
- Migrations set `lock_timeout` to 5 seconds and fail instead of queueing behind long transactions.

## Roles

Migration `0001` creates the group role `vaidya_app` (NOLOGIN) when missing, so the migration role needs `CREATEROLE` the first time, or an operator creates `vaidya_app` beforehand. Create the application login outside migrations, because its password is a secret, and grant it membership in `vaidya_app`. The downgrade leaves the role in place, as roles are shared by all databases in a cluster.

## Planned order

| Revision | Tables | Status |
| --- | --- | --- |
| 0001 | users, workspaces, workspace_members, audit_events | Implemented |
| 0002 | cases, artifacts | PLANNED |
| 0003 | analysis_jobs, workflow_runs, agent_runs, model_registry, model_runs | PLANNED |
| 0004 | observations, knowledge_sources, evidence_chunks | PLANNED |
| 0005 | review_records, claims, verification_results, claim_evidence, contradictions | PLANNED |
| 0006 | reports, graph_nodes, graph_edges, evaluation_runs | PLANNED |

Row-level security for `users` and `workspaces` belongs in 0002 at the latest.
