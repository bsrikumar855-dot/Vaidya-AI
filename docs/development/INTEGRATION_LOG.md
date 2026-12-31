# Integration Log

Newest first. Record contract changes, cross-division requests, approvals and integration results. Format: date, author, subject, decision or request, link.

## 2026-12-31 — Claude Code — Remaining intelligence tasks

- New literature connectors (all disabled), terminology and retraction pipelines, DICOM metadata redaction. Contracts are unchanged.
- Behaviour changes: E23 `run_evaluation` requires `execution_mode: "LIVE"`; E02 `redact` accepts DICOM; `decisions` in request inputs are discarded; E11 edges carry provenance.
- [Durable execution requirements](../intelligence/DURABLE_EXECUTION_REQUIREMENTS.md) is review input for the proposed ADR-0021, with a proposed display mapping for the Master PRD v2.0 verdict names. Neither is approved.
- PRD gaps proposed for the backlog: the Master PRD is not yet reconciled into `requirements.yaml`; `EvidenceSource` has no data-processing date, which ClinicalTrials.gov terms require for display; E07 has no operation that returns a cited answer.
- Licence question for the owner: the storage gate accepts CC BY-NC.

## 2026-12-29 — Claude Code — Resume and vector index

- Platform requirements for resumable runs: `Services.checkpoints` and a secret `Services.checkpoint_key` (16 bytes or more). A checkpoint holds clinical content, although [integration architecture](../architecture/INTEGRATION_ARCHITECTURE.md) says state references only: protect it as clinical data. An ADR is needed before a database store is built.
- The platform must hold a job lease: two workers must not resume one run. Older checkpoints can be replayed by anyone who can write to the store.
- A call in flight at a crash is charged an estimate (`max_cost_usd / max_agent_steps`), not its real cost, and its time is not counted. The platform should cap retries.
- `EvidenceStore` now requires `sources()`.
- `Services.vector_index` takes the Qdrant adapter; the index is rebuilt from the evidence store.

## 2026-12-29 — Claude Code — Intelligence engines and facade

- Branch `feature/claude-intelligence`. Shared contracts unchanged. Entry point and platform requests: [integration guide](../handoff/INTELLIGENCE_INTEGRATION_GUIDE.md).
- `uv.lock` and the root `pyproject.toml` changed (new intelligence dependencies, all permissive licences as published; PyMuPDF not used). Codex: merge the lockfile by regenerating it.
- Codex-owned `.github/workflows/ci.yml`: `pip-audit` now ignores `CVE-2026-137940` only (owner approved). Remove it once a fixed Pillow exists.
- Agent registry: A02, A03 and A05 may now call the engines their workflows use (E01, E02 or E05).

## 2026-12-29 — Repository owner — History of `main` and `develop` rewritten

- The owner asked for the Phase 0 commits to carry their name. Authors and commit messages changed; every commit kept its files. Commit ids after `f53645d` changed: the foundation merge `156a9f1` is now `8f90422`.
- **Codex:** `feature/codex-platform` still contains the old commits. Before merging, replay its own commits onto the new `develop`: `git rebase --rebase-merges --onto origin/develop 4130adc feature/codex-platform`. Do not merge the branch unchanged, or the old history returns.
- Every other clone must fetch and move to the new branches instead of merging the old ones.

## Platform integration branch

- Applied the platform changes from `4130adc..e51aa09` on top of the rewritten `develop` baseline. The original feature branch remains the source of individual commits.

## 2026-12-29 — Codex — Audited platform API client

- The typed fetch client is generated from the served OpenAPI schema with an isolated generator that passes npm audit. CI checks snapshot drift and compares against the PR base once it contains a snapshot. [Client guide](../../packages/api-client/README.md)

## 2026-12-29 — Codex — Platform API contract and request limits

- Added body caps and Redis request budgets. Future job endpoints should also declare their limits. The generated SDK prototype is pending a dependency tree that passes audit. [Security controls](../security/SECURITY_POLICY.md#request-limits)

## 2026-12-29 — Codex — Platform retention and offline replay

- Migration `0009` gives a dedicated offline restore login workspace-scoped replay rights. The retention sweep verifies versioned storage deletion. Future analysis stores still require their own replay and deletion rules. [Data lifecycle](../database/DATA_LIFECYCLE.md)

## 2026-12-29 — Codex — Platform erasure

- Migration `0008` queues artifact and case erasure, records owner-managed holds, and supports workspace-scoped processing. Durable analysis integration must add cancellation, dependency checks and deletion or preservation rules for its own stores before enabling erasure there. [Data lifecycle](../database/DATA_LIFECYCLE.md)

## 2026-12-29 — Codex — Quarantine copy reconciliation

- Migration `0007` adds a cleanup timestamp and a narrow maintenance role for accepted artifacts. The operator command verifies accepted bytes before clearing redundant quarantine keys. [Storage runbook](../../infrastructure/storage/README.md#reconcile-quarantine-copies)

## 2026-12-29 — Codex — Private artifact transport

- Existing Artifact v1 types are unchanged. Artifact IDs resolve to private storage through the platform; future workers need current case authorization and accepted validation status before reading bytes. The E02 privacy engine and DICOM remain separate. [Artifact API rules](../api/API_CONTRACTS.md)
- Signed SeaweedFS and native ClamAV fixture tests passed locally. Production scanner provisioning and reconciliation remain open. [Platform audit](../audits/PLATFORM_AUDIT_REPORT.md)

## 2026-12-29 — Codex — Workspace and case access checkpoint

- Migration `0005` adds workspace invitations and restricted cases. Future artifact, job and result APIs must enforce parent case visibility, including on retry paths. No shared versioned clinical contract changed. [Authorization matrix](../security/AUTHORIZATION_MATRIX.md) · [Database schema](../database/DATABASE_SCHEMA.md)
- Open dependencies remain Docker-capable verification for live Keycloak and review of the durable execution schema. [Blockers](BLOCKERS.md)

## 2026-12-29 — Codex — Platform core checkpoint

- Platform branch based on owner-approved foundation `4130adc`. Shared contract version remains v1.0.0.
- Open requests for the intelligence division include [reviewing ADR-0021](../decisions/ADR-0021-durable-execution-records.md) and confirming the facade readiness and nested evidence ownership requirements in the [platform integration guide](../handoff/PLATFORM_INTEGRATION_GUIDE.md).

## 2026-12-29 — Claude Code — Phase 0 foundation

- Shared contracts v1.0.0 established: 26 schemas, generated Python and TypeScript types, shared examples and one job state machine.
- Backend and intelligence run in one Python workspace; the backend may import `intelligence`, not the reverse.
- Object storage is SeaweedFS instead of MinIO ([ADR-0019](../decisions/ADR-0019-object-storage.md)).
- Work was done on `claude/vibrant-dirac-xr04ec` ([reason](GIT_WORKFLOW.md)).
- The independent audit tightened the contracts before first use, so the version stays 1.0.0. Codex: new planned operations are in [openapi.yaml](../api/openapi.yaml), and `BACKEND-020` now precedes `BACKEND-009`.
- **Foundation approved (`FOUNDATION-009`)** by the repository owner on 2026-12-29, in the Claude Code session that built it. The approval did not settle the open decisions in [BLOCKERS.md](BLOCKERS.md) and did not include a merge into `main`.

## Open requests

- Review the [ADR-0021 engineering proposal](../audits/DURABLE_EXECUTION_REVIEW.md) against the combined platform and intelligence revision. Resolve checkpoint storage and erasure policy, lease fencing, and the event and result commit boundaries before adopting durable persistence or wiring workers.
- Claude Code handoff for `ENGINE-013` and `INTEGRATION-002` (local verification blocker). On Windows, `pytest intelligence/tests/test_workflows.py -k test_resume_after_the_process_is_killed` fails at `os.fork()` with `AttributeError`. The test came from the merged intelligence baseline. Verify it in Ubuntu CI and consider a portable child-process fixture that preserves a real forced exit and restart. [Crash-recovery test](../../intelligence/tests/test_workflows.py)

See the platform checkpoint above and [blockers](BLOCKERS.md).
