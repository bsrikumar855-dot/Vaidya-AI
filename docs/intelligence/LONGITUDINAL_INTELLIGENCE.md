# Longitudinal Intelligence

Design for E17 (FR-0901, FR-0902). Status: NOT_STARTED. Flow: [WF-12](../architecture/WORKFLOWS.md#wf-12-longitudinal-case-comparison). E17 is deterministic; no language model computes values.

## Time

Use, in order: specimen collection time, observation time, report time with limitation `REPORT_TIME_USED`. Upload time is never used. Partial dates keep their precision, and items without a date appear in a separate undated list.

## Comparability

| Check | If it fails |
| --- | --- |
| Same code, or a label match confirmed by a reviewer | Separate series |
| Same unit dimension, or a reviewed analyte-specific conversion | Not compared |
| Same specimen and method where known | Compared with a limitation |
| Reference ranges equal | Shown with each point's own range |
| Readability `READABLE` | `UNCERTAIN` shown differently and left out of change calculation |

Output per series: ordered points, absolute change, relative change (null when the earlier value is zero), interval and excluded points with reasons.

## Wording

State direction and size: "rose from 1.1 to 1.6 mg/dL over 14 days". Do not state "improved", "worsened" or a cause. With two points say "change", not "trend". Interpretation is a claim and goes through verification and review.

Conflicts in time, such as a result dated before its collection, go to E18 as `TEMPORAL`.

V2 adds comparison of imaging studies. It needs matched views and a model evaluated for change detection; subtracting the scores of two single-image predictions is not acceptable.

Evaluation: property tests for ordering and conversion, exact expected results on synthetic timelines, and zero comparisons across incompatible units.
