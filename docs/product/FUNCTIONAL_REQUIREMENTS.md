# Functional Requirements

Requirement texts live only in [requirements.yaml](requirements.yaml). This page adds the interpretation that the one-line texts leave open. Tasks, owners and status: [REQUIREMENTS_TRACEABILITY.md](../development/REQUIREMENTS_TRACEABILITY.md).

| Module | Requirements | Engines and agents | Clarifications |
| --- | --- | --- | --- |
| M01 | FR-0101 – FR-0104 | — | The identity provider stores credentials; Vaidya AI never does. A user can belong to several workspaces but works in one at a time. A workspace always keeps at least one owner. |
| M02 | FR-0201 | E24 | Every number links to the records it counts. No trend or "accuracy" figure appears without an evaluation behind it. |
| M03 | FR-0301, FR-0302 | E01, E02 | Subject labels are pseudonyms; the form warns against names, dates of birth and record numbers. Closing stops new analyses, archiving also hides the case from default lists. |
| M04 | FR-0401 – FR-0405 | E01–E05, A02 | Printed text and unit are kept beside normalized ones. Handwriting is out of scope for V1 and treated as unreadable. |
| M05 | FR-0501 – FR-0507 | E06, E21, A03 | V1 accepts frontal chest radiographs only, unless the selected model's verified manifest covers more. Output is a model observation, not a diagnosis. |
| M06 | FR-0601 – FR-0603 | E09, E10, E12, E18, E19, A04, A06, A07 | Verdicts: `SUPPORTED`, `REFUTED`, `CONFLICTING`, `INSUFFICIENT_EVIDENCE`, `VERIFIER_UNAVAILABLE`. "Independent" means a separate run without the generator's reasoning, and a different model where policy allows. |
| M07 | FR-0701 – FR-0703 | E07–E10, E12, A04 | Only registered sources are searched. The answer language is that of the evidence, not advice to the reader. |
| M08 | FR-0801, FR-0802 | E16, E15, A05 | Fusion links observations; it does not merge or average them. |
| M09 | FR-0901, FR-0902 | E17 | Missing dates stay missing. Values with different or unknown units are listed, not plotted together. |
| M10 | FR-1001, FR-1002 | E11, E18, A07 | The graph is stored in PostgreSQL. Only a reviewer can explain a contradiction, and it stays visible. |
| M11 | FR-1101, FR-1102 | E13, E14, E24, A01 | Prompts and inputs may hold clinical text and need case access. |
| M12 | FR-1201, FR-1202 | E22, A08 | A decision applies to one version of one subject. Changing a report creates a new version that starts unreviewed. |
| All | FR-1301 – FR-1305 | E13, E14, E20 | Budgets cover cost, time and agent steps, and are set on submission within workspace limits. |
