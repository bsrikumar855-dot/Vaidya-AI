# UI and UX Specification

Owner: Codex. Per-route detail: [PAGE_SPECIFICATIONS.md](PAGE_SPECIFICATIONS.md). Visual rules: [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md).

## Who it serves

[Personas](../product/USER_PERSONAS.md) work in two modes: tracing one value back to its source, and deciding whether a finding stands. Both need density, stable layout and quick comparison more than overview charts.

## Principles

1. **Source first.** Any value, claim or finding is one action away from the exact page, region or passage behind it.
2. **Status before content.** Review state, execution mode and limitations are read before the finding, not after.
3. **Disagreement side by side.** Supporting and contradicting evidence get equal space and weight.
4. **Absence is information.** Abstained, unreadable, unavailable and empty are different states with different words.
5. **Progressive disclosure.** Summary, then evidence, then run detail. Limitations and warnings are never behind a disclosure.
6. **The person decides.** Nothing is preselected in a review, and approval is never the default or largest button.

## Shell

A sticky research-use notice, a header with logo and theme, and a navigation column grouped as Workspace, Studios, Evidence, Oversight, System. The column can be hidden on a desktop and starts closed on a phone; the choice is remembered. When workspaces exist, the workspace switcher joins the header and the open case stays visible in every studio.

## States every view must define

| State | Meaning | Presentation |
| --- | --- | --- |
| Loading | Waiting for data that exists | Text status, layout kept stable, no fake rows |
| Empty | The query worked and found nothing | Says so and offers the first action |
| Unavailable | The capability cannot run | The reason from the backend and what still works |
| Abstained | The system declined to conclude | The `SAFE-` rule in plain words; not styled as an error |
| Error | Something failed | What failed, whether retrying helps, the correlation id |
| Denied | Not permitted | Does not reveal whether the item exists |
| Fixture | Contract-test data | A permanent label: "Test fixture, not medical inference" |
| Unknown | The backend did not answer | "Status unknown", never the last known value |

## Main journeys

1. **Document to finding.** Case, upload, validation and privacy status, document studio, select a value, see its source, send to review.
2. **Claim check.** Enter a claim, see the atomic claims, compare evidence columns, open a passage at its source.
3. **Review.** Queue, finding with sources and contradictions, approve, reject or correct with a reason, next item.
4. **Report.** Choose reviewed findings, check unresolved contradictions, generate a version, export.

Steps for the system side: [WORKFLOWS.md](../architecture/WORKFLOWS.md).

## Responsive behaviour

Phones support reading, status and simple reviews. Document and image viewers work on a phone but show one pane at a time; the full side-by-side layout starts at 1024 px. Diagnostic-quality image display is not claimed on any device.
