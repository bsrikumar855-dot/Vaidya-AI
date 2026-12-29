# Implementation Plan

Tasks, dependencies and status: [MASTER_BACKLOG.md](MASTER_BACKLOG.md). This page explains the order and the exit gate of each phase.

```mermaid
flowchart LR
  P0[P0 Foundation] --> P1[P1 Platform core]
  P0 --> P2
  P1 --> P2[P2 Documents and knowledge]
  P2 --> P3[P3 Imaging, retrieval, verification]
  P3 --> P4[P4 Orchestration, fusion, review]
  P4 --> P5[P5 Hardening and V1]
  P5 --> P6[P6 V2] --> P7[P7 V3]
```

| Phase | Codex | Claude Code | Exit gate |
| --- | --- | --- | --- |
| P0 | — | Foundation | `FOUNDATION-009`: owner approval |
| P1 | Identity, isolation, cases, uploads, jobs, API client, first screens | Start `TEST-001`, `KNOWLEDGE-001`, `MODEL-002`, `MODEL-003`, which depend only on P0 | Isolation suite passes; a job runs and is cancelled end to end |
| P2 | Document API and studio | E01–E05, E08, E14, E23, E24, A02 | `INTEGRATION-003` passes in Compose without a GPU |
| P3 | Imaging, claims and research APIs and studios | E06, E07, E09, E10, E12, E18, E19, E21; A03, A04, A06; model evaluations | `INTEGRATION-004` passes, including unavailable-model and unavailable-verifier paths |
| P4 | Remaining studios, review and report services | E11, E13, E15–E17, E20, E22; A01, A05, A08, A07 | `INTEGRATION-005`: canonical flow from upload to reviewed report |
| P5 | Egress, encryption, retention, staging, load | Injection and safety regression suites | `INTEGRATION-006`: V1 gate |
| P6, P7 | Viewer and GPU deployment, localization | V2 and V3 models | `INTEGRATION-007`, then per-capability gates |

## Longest dependency risks

1. **Isolation before data.** Nothing stores case data until `BACKEND-003` is done.
2. **Execution path.** `INTEGRATION-002` joins the divisions; most engines wait for it. Do it as soon as `BACKEND-007`, `BACKEND-009` and `ENGINE-024` allow.
3. **Evaluation before enablement.** `ENGINE-023` and `TEST-001` come early because model choices depend on them.
4. **Licences.** `MODEL-002`, `KNOWLEDGE-001` and the PDF library decision can stall whole phases. Start them first; they need reading, not code.

No calendar dates are given: capacity is unknown and an estimate would be a guess.
