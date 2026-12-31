# Session Resume

Short, current and overwritten at the end of each session. History belongs in [INTEGRATION_LOG.md](../development/INTEGRATION_LOG.md).

## Now

2026-12-31, intelligence: 20 of 59 tasks `WORKING` on `feature/claude-intelligence`. Next, without outside input: calibrate E10's cutoff on separate data, improve degraded-scan extraction, add model manifests for OCR and retrieval, wire a cited-answer operation into E07. Blocked: X-ray model (owner deferred it), Qdrant server test, database stores, licensed datasets, live literature sources.

- **State:** Phase 0 is complete, approved by the owner and merged into `main` on 2026-12-29 (`8f90422`). `develop` was created from that commit. Results: [FOUNDATION_COMPLETION_REPORT.md](FOUNDATION_COMPLETION_REPORT.md).
- **Intelligence division:** no Phase 1 work has started, and the owner asked not to build anything further for now. When the owner asks to continue, begin with `TEST-001` ([handoff](CLAUDE_CODE_HANDOFF.md)).
- **Platform division:** Codex works on `feature/codex-platform`; its state is recorded there.
- **Open decisions:** [BLOCKERS.md](../development/BLOCKERS.md), first B-01, B-02, B-04 and B-08.
- **Do not:** merge into `main` without the owner's explicit request.

## Resuming

1. Follow the reading order in [AGENTS.md](../../AGENTS.md).
2. `git status`, `git log --oneline -10`, and check for an open pull request.
3. `make setup`, then `make validate`. If it fails on an unchanged checkout, fix or report that first.
4. Pick a task whose dependencies are `WORKING`, and set it to `IN_PROGRESS` in `backlog.yaml`.

## Leaving

Replace the "Now" section with: branch and last commit, what works with evidence, what is half-finished and where, the exact next step, and new blockers.
