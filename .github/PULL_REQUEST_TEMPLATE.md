## What and why

<!-- One paragraph. Reference backlog tasks (ENGINE-001) and requirements (FR-0401). -->

## Division and paths

<!-- Claude Code (intelligence), Codex (platform) or shared. See docs/development/OWNERSHIP_MATRIX.md. -->

## Test evidence

<!-- Exact commands with result: passed, failed, skipped, blocked or not run. -->

| Command | Result |
| --- | --- |
|  |  |

## Contracts

- [ ] No shared contract changed, **or** the JSON Schema was changed first, `make contracts` was run, both divisions are reviewers and the version bump follows docs/handoff/SHARED_CONTRACTS.md
- [ ] New or changed database migration has a named owner and was run up and down

## Medical safety

- [ ] No fabricated output, citation, metric or confidence value
- [ ] Missing models, engines or evidence end in an explicit unavailable or abstained state
- [ ] `FIXTURE` data cannot reach a user as genuine output
- [ ] Unreviewed findings are not shown as approved
- [ ] Only synthetic or licensed de-identified data; no secrets

## Records

- [ ] Implementation status, blockers and handoff notes are updated
