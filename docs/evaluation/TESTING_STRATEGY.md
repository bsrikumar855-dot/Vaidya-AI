# Testing Strategy

## Result vocabulary

| Term | Meaning | Counts as evidence |
| --- | --- | --- |
| Passed | Executed and all assertions held | Yes |
| Failed | Executed and an assertion or the run failed | Yes, of a defect |
| Skipped | Deliberately not executed because a declared precondition is absent (for example no `integration` services); reason printed | No |
| Blocked | Cannot be executed because of an external obstacle recorded in [BLOCKERS.md](../development/BLOCKERS.md) | No |
| Not run | Exists or is planned, but was not executed in this report | No |

Report the exact command, exit code, counts per term, commit and date. "Configuration validated" is not "deployed"; "manifest validated" is not "model tested". A skipped or blocked required test fails a release gate.

## Layers

| Layer | Location | Proves | Runs |
| --- | --- | --- | --- |
| Contract | `packages/shared-contracts/tests`, `tests/contract` | Python and TypeScript accept and reject the same payloads | every pull request |
| Unit | beside each package | Logic, state transitions, refusals | every pull request |
| Integration | `backend/tests`, `tests/integration`, marker `integration` | Real PostgreSQL, Redis, Qdrant and storage behaviour | pull request when services are available |
| Security | `tests/security` | `SECT-*` | pull request once enforcement exists |
| Safety | `evaluation/safety`, `tests/security` | `SAFET-01` to `SAFET-12` | every pull request once enforcement exists |
| End to end | `tests/e2e` | User journeys in a real browser | before release |
| Regression | `tests/regression` | Fixed defects stay fixed | every pull request |
| Load | `tests/load` | NFR-01, NFR-02 | before release |
| AI evaluation | `evaluation/` | Quality on versioned datasets | scheduled and before release |

## Rules

1. Every feature tests its refusal path first: missing dependency, invalid input, unauthorized caller, timeout.
2. Tests use synthetic data and set `execution_mode=FIXTURE`. A fixture test never supports a quality claim.
3. LLM calls are faked at the provider adapter in unit tests. Live provider tests are opt-in and reported as skipped by default.
4. Do not weaken, delete or skip a failing test to get green. A justified change is reviewed separately.
5. A bug fix starts with a failing test.
6. Test ids (`SAFET-04`, `SECT-03`) appear in the test name so that traceability can find them.
