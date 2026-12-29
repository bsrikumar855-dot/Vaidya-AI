# Definition of Done

## Every task

- [ ] Acceptance criteria in the backlog are met, each shown by a test or a recorded manual check.
- [ ] Failure paths are tested, not only the successful one.
- [ ] `make validate` passes; CI is green.
- [ ] Contracts, OpenAPI, migrations and documents match the code.
- [ ] No new dependency without a licence check and a `TECH_STACK.md` entry.
- [ ] `backlog.yaml` has honest `status`, `evidence` and `blockers`; generated documents are current.
- [ ] Reviewed by the accountable owner and by consulted parties for shared paths.

## In addition

| Kind | Also required |
| --- | --- |
| Engine | All four protocol methods; readiness fails without its dependencies; output validated; registry entry updated; evaluation run stored |
| Agent | Tool allowlist and budget tests; injection corpus passes; versioned prompt |
| Model | Manifest without `pending_validation`; model card; benchmark on a licensed set; checksum verified on load |
| Endpoint | Role and workspace-isolation tests; `x-implementation-status` updated; audit event |
| Screen | Loading, empty, error and unavailable states; keyboard and axe checks; reduced motion; both themes |
| Migration | Upgrade and downgrade on PostgreSQL; row-level security for tenant tables |
| Safety rule | Test that shows the unsafe input is stopped, and that no agent can bypass it |

## Status meaning

`SCAFFOLDED` is structure without function. `UNVERIFIED` is written but not proven. `WORKING` needs evidence; the backlog script rejects it otherwise. If something cannot be checked, use `UNVERIFIED` or `BLOCKED` and say why.
