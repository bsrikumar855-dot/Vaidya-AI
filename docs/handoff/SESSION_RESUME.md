# Session Resume

Short, current and overwritten at the end of each session. History belongs in [INTEGRATION_LOG.md](../development/INTEGRATION_LOG.md).

## Now

- **State:** Platform core is on `feature/codex-platform`, based on the approved foundation at `4130adc`. API request and identity limits are implemented at `6493ed1`. See the [status](../development/CODEX_IMPLEMENTATION_STATUS.md) and [audit](../audits/PLATFORM_AUDIT_REPORT.md).
- **Waiting for:** a Docker-capable environment for live OIDC and Compose checks, and a decision on [ADR-0021](../decisions/ADR-0021-durable-execution-records.md).
- **Next:** complete ADR-0021 review, then implement durable jobs, events, cancellation and intelligence migrations. Land the generated API baseline and verify the protected comparison in hosted CI. The production retention schedule, live identity and scanner evidence, and recovery drill still need deployment decisions.
- **Integration:** the owner-approved branch and platform branch require reviewed integration into the common development baseline.

## Resuming

1. Follow the reading order in [AGENTS.md](../../AGENTS.md).
2. `git status`, `git log --oneline -10`, and check for an open pull request.
3. `make setup`, then `make validate`. If it fails on an unchanged checkout, fix or report that first.
4. Pick a task whose dependencies are `WORKING`, and set it to `IN_PROGRESS` in `backlog.yaml`.

## Leaving

Replace the "Now" section with: branch and last commit, what works with evidence, what is half-finished and where, the exact next step, and new blockers.
