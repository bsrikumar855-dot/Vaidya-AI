# Accessibility

Target: WCAG 2.2 AA (NFR-03). Owner: Codex. Status: `PARTIAL`. The shell checks below run in tests; no audit with assistive technology has been done.

## Verified in tests

| Check | Where |
| --- | --- |
| Text 4.5:1 and control outline 3:1 in both themes | `packages/design-system/tests/contrast.test.ts` |
| Skip link moves focus to `<main>` | `tests/e2e/shell.spec.ts` |
| Navigation toggles work from the keyboard | `tests/e2e/shell.spec.ts` |
| Exactly one `h1` on each of the 18 routes | `tests/e2e/shell.spec.ts` |
| No horizontal overflow on a phone | `tests/e2e/shell.spec.ts` |

## Built in, not automatically tested

Landmarks and labelled navigation, `aria-current` on the active link, `aria-expanded` on toggles, visible focus outline, status regions with `role="status"`, native radio buttons for the theme, reduced motion.

## Requirements for feature work

- Every task works from the keyboard, including viewers. Pan, zoom, window/level and overlay controls need buttons or documented keys besides drag.
- Targets are at least 24 by 24 px.
- Canvas and graph views need a text equivalent: the evidence graph has a list of nodes and relations, the image viewer a list of observations, charts a data table.
- Status changes from job events are announced politely and at most once per state.
- Approve, reject and correct are separate, labelled buttons with a confirmation step; colour or position never distinguishes them alone.
- Forms keep entered values after an error, move focus to the error summary and describe the fix.
- Session expiry warns ahead of time and does not discard a review in progress.
- The research-use notice stays in the reading order of every page.

## Outstanding

Add axe checks to the e2e suite, and test with NVDA and VoiceOver before V1. Track them in the [backlog](../development/MASTER_BACKLOG.md).
