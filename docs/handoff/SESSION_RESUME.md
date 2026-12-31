# Session Resume

Short, current and overwritten at the end of each session. History belongs in [INTEGRATION_LOG.md](../development/INTEGRATION_LOG.md).

## Now

- **Platform completion checkpoint:** `feature/codex-phase2` incorporates `develop` through PR #15. [PR #14](https://github.com/bsrikumar855-dot/Vaidya-AI/pull/14) includes archived-case restoration and server-side case search and status filtering. [Audit and integration checkpoint](../audits/PLATFORM_COMPLETION_CHECKPOINT.md) · [Endpoint coverage](../audits/API_ENDPOINT_COVERAGE.md) · [ADR-0021 review](../audits/DURABLE_EXECUTION_REVIEW.md). Continue independent administration work while durable execution awaits approval.

- **Imaging Studio:** The independent `FRONTEND-006` slice previews accepted case PNGs and JPEGs with zoom and the protected original download. DICOM, inference and overlays remain pending. Continue independent platform work while ADR-0021 and the durable job schema remain open.

- **State:** Phase 0 is complete, approved by the owner and merged into `main` on 2026-12-29 (`8f90422`). `develop` was created from that commit. Results: [FOUNDATION_COMPLETION_REPORT.md](FOUNDATION_COMPLETION_REPORT.md).
- **Intelligence division (2026-12-31):** 20 of 59 tasks `WORKING`. Next independent work includes calibrating E10 on separate data, improving degraded-scan extraction, adding OCR and retrieval model manifests, and wiring cited answers into E07. The owner deferred the X-ray model. Qdrant server testing, database stores, licensed datasets and live literature sources remain open.
- **Platform division:** The develop-based integration branch includes the platform checkpoint and generated API client. See the [status](../development/CODEX_IMPLEMENTATION_STATUS.md) and [audit](../audits/PLATFORM_AUDIT_REPORT.md).
- **Independent Phase 2:** `feature/codex-phase2` includes the [PRD backlog map](../development/PRD_BACKLOG_MAP.md), case PDF listing and upload, inline preview, embedded-text reading, bookmarks, labeled page navigation and explicit preview recovery states under `FRONTEND-005`. Clinical extraction, OCR warnings and source highlighting require `BACKEND-011`. Backend worker integration awaits [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) approval and the durable job schema.
- **Open decisions:** [BLOCKERS.md](../development/BLOCKERS.md), first B-01, B-02, B-04 and B-08.
- **Do not:** merge into `main` without the owner's explicit request.
- **Waiting for:** a Docker-capable environment for live OIDC and Compose checks, and a decision on [ADR-0021](../decisions/ADR-0021-durable-execution-records.md).
- **Next:** complete ADR-0021 review, then implement durable jobs, events, cancellation and intelligence migrations. Land the generated API baseline and verify the protected comparison in hosted CI. The production retention schedule, live identity and scanner evidence, and recovery drill still need deployment decisions.

## Resuming

1. Follow the reading order in [AGENTS.md](../../AGENTS.md).
2. `git status`, `git log --oneline -10`, and check for an open pull request.
3. `make setup`, then `make validate`. If it fails on an unchanged checkout, fix or report that first.
4. Pick a task whose dependencies are `WORKING`, and set it to `IN_PROGRESS` in `backlog.yaml`.

## Leaving

Replace the "Now" section with: branch and last commit, what works with evidence, what is half-finished and where, the exact next step, and new blockers.
