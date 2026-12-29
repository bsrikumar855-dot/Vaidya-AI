# Release Quality Gates

A gate is met only with recorded evidence: command, exit code, commit. Unknown counts as not met.

| Gate | Foundation (Phase 0) | V1 | V2 / V3 |
| --- | --- | --- | --- |
| G1 Contracts | Generated files current; Python and TypeScript tests pass | plus backward compatibility against the last release | same |
| G2 Build and static checks | Lint, types, builds pass | same | same |
| G3 Tests | Unit and startup tests pass; skips listed | plus integration and end to end, no required skips | plus new modality suites |
| G4 Security | No secret found; dependency findings triaged | `SECT-*` pass; no open critical or high finding; external review recommended | repeat |
| G5 Safety | Unimplemented capabilities refuse explicitly | `SAFET-01`–`12` at 100% | repeat for each new capability |
| G6 AI quality | Not applicable, nothing to evaluate | Each enabled engine meets its frozen threshold | per new model |
| G7 Data and licences | No real patient data; dependency licence issues recorded | Every dataset, model and source has a verified licence | same |
| G8 Performance | Not applicable | NFR-01 and NFR-02 measured | same |
| G9 Accessibility | Basic checks on the shell | WCAG 2.2 AA audit | same |
| G10 Documentation | Links resolve; status honest | plus model cards and runbooks | same |

## Rules

- A capability that misses G5 or G6 ships **disabled**; it does not block the rest of the release.
- G4 and G5 cannot be waived. Any other waiver names an owner, reason and expiry in the release notes.
- The person who implemented a capability cannot be the only approver of its gate.
- Passing all gates makes a research release. It does not make the product clinically validated.
