# Session Resume

Short, current and overwritten at the end of each session. History belongs in [INTEGRATION_LOG.md](../development/INTEGRATION_LOG.md).

## Now

- **State:** Phase 0 foundation is on `claude/vibrant-dirac-xr04ec`. Verified; results: [FOUNDATION_COMPLETION_REPORT.md](FOUNDATION_COMPLETION_REPORT.md).
- **Waiting for:** owner review (`FOUNDATION-009`) and the decisions in [BLOCKERS.md](../development/BLOCKERS.md), first B-01, B-02, B-04 and B-08.
- **Next, after approval:** merge, create `develop`, set up [worktrees](../development/PARALLEL_DEVELOPMENT_STRATEGY.md), then start from the [Claude Code](CLAUDE_CODE_HANDOFF.md) and [Codex](CODEX_HANDOFF.md) handoffs.
- **Do not:** start Phase 1 before approval.

## Resuming

1. Follow the reading order in [AGENTS.md](../../AGENTS.md).
2. `git status`, `git log --oneline -10`, and check for an open pull request.
3. `make setup`, then `make validate`. If it fails on an unchanged checkout, fix or report that first.
4. Pick a task whose dependencies are `WORKING`, and set it to `IN_PROGRESS` in `backlog.yaml`.

## Leaving

Replace the "Now" section with: branch and last commit, what works with evidence, what is half-finished and where, the exact next step, and new blockers.
