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

## 2026-12-29 — Claude Code — Phase 0 foundation

- Shared contracts v1.0.0 established: 26 schemas, generated Python and TypeScript types, shared examples and one job state machine.
- Backend and intelligence run in one Python workspace; the backend may import `intelligence`, not the reverse.
- Object storage is SeaweedFS instead of MinIO ([ADR-0019](../decisions/ADR-0019-object-storage.md)).
- Work was done on `claude/vibrant-dirac-xr04ec` ([reason](GIT_WORKFLOW.md)).
- The independent audit tightened the contracts before first use, so the version stays 1.0.0. Codex: new planned operations are in [openapi.yaml](../api/openapi.yaml), and `BACKEND-020` now precedes `BACKEND-009`.
- **Foundation approved (`FOUNDATION-009`)** by the repository owner on 2026-12-29, in the Claude Code session that built it. The approval did not settle the open decisions in [BLOCKERS.md](BLOCKERS.md) and did not include a merge into `main`.

## Open requests

None.
