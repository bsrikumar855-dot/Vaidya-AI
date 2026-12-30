# Master PRD v2.0 backlog map

The [Master PRD v2.0](../product/source/Vaidya_AI_Master_PRD.pdf) groups requirements by product area. The [requirement register](../product/requirements.yaml) assigns repository IDs at a finer level. The [generated traceability matrix](REQUIREMENTS_TRACEABILITY.md) lists their tasks, contracts, tests and recorded evidence. A mapping identifies the work that addresses a requirement. The [master backlog](MASTER_BACKLOG.md) remains the authority for task status.

## Functional requirements

| PRD §6 | Repository requirements | Backlog tasks and open scope |
| --- | --- | --- |
| FR-01 Identity and workspaces | FR-0101–FR-0104, SEC-01–SEC-03, SEC-09 | BACKEND-001–004, BACKEND-010, FRONTEND-002, FRONTEND-004. Live OIDC and future-resource isolation retain their verification gates. |
| FR-02 Command Center | FR-0201, NFR-05 | BACKEND-018, FRONTEND-015, ENGINE-024. Usage, failures and capabilities must come from authorized execution records. |
| FR-03 Case management | FR-0301–FR-0302, SEC-03, SEC-04, SEC-10 | BACKEND-005–006, FRONTEND-003, SECURITY-002, SECURITY-005. Restoring an archived case requires an explicit acceptance criterion. Erased records follow the deletion and backup replay policies. |
| FR-04 Document intelligence | FR-0401–FR-0405, SAFE-03 | ENGINE-001–005, MODEL-001, AGENT-002, BACKEND-011, FRONTEND-005, INTEGRATION-003. Review corrections map to BACKEND-016 and FRONTEND-013. |
| FR-05 Medical imaging | FR-0501–FR-0507, SAFE-01, SAFE-02, SAFE-11 | MODEL-002–004, ENGINE-006, ENGINE-014, ENGINE-021, AGENT-003, BACKEND-012, FRONTEND-006, INTEGRATION-004. V2 uses MODEL-007–009, FRONTEND-017 and INTEGRATION-007. V3 uses MODEL-010–012. |
| FR-06 Claim verification | FR-0601–FR-0603, SAFE-04–SAFE-08 | ENGINE-009–010, ENGINE-012, ENGINE-015, ENGINE-018–020, AGENT-005–007, BACKEND-013, FRONTEND-007, INTEGRATION-004. |
| FR-07 Research Copilot | FR-0701–FR-0703, SAFE-04–SAFE-05 | KNOWLEDGE-001–006, ENGINE-007–010, ENGINE-012, AGENT-004, BACKEND-013, FRONTEND-008, INTEGRATION-004. Publication comparison and saving evidence need explicit acceptance criteria under FRONTEND-008. |
| FR-08 Multimodal workspace | FR-0801–FR-0802, SAFE-06 | ENGINE-016, BACKEND-014, FRONTEND-009, INTEGRATION-005. V2 expands through ENGINE-025 and INTEGRATION-007. |
| FR-09 Longitudinal case intelligence | FR-0901–FR-0902, SAFE-06 | ENGINE-005, ENGINE-017, BACKEND-014, FRONTEND-010. V2 uses ENGINE-025 and FRONTEND-017. |
| FR-10 Evidence graph | FR-1001–FR-1002, SEC-03 | ENGINE-011, ENGINE-018, BACKEND-014, FRONTEND-011, INTEGRATION-005. |
| FR-11 Execution Observatory | FR-1101–FR-1102, NFR-04–NFR-05 | BACKEND-007–009, BACKEND-015, BACKEND-020, ENGINE-024, FRONTEND-012, DEVOPS-001, INTEGRATION-002. Worker integration requires ADR-0021 approval and the durable schema. |
| FR-12 Review and reports | FR-1201–FR-1202, SAFE-12 | BACKEND-016–017, FRONTEND-013–014, AGENT-008, INTEGRATION-005. |

PRD §3 and §§7–11 also map cross-module orchestration, routing and uncertainty to FR-1301–FR-1303 and ENGINE-013–014, ENGINE-020, AGENT-001, INTEGRATION-002 and INTEGRATION-005. V3 voice and multilingual work maps to FR-1304–FR-1305, AGENT-009, ENGINE-026 and FRONTEND-018. V3 FHIR-compatible exports have no dedicated backlog task.

## Non-functional targets

The PRD and repository reuse several NFR numbers for different subjects. Use the repository IDs when filing or updating a task.

| PRD §19 | Repository requirements and backlog disposition |
| --- | --- |
| NFR-01 API latency | NFR-01, TEST-002. The documented load and hardware are part of acceptance. |
| NFR-02 Asynchronous work | NFR-02, NFR-04, BACKEND-007–008, INTEGRATION-002. |
| NFR-03 Accessibility | NFR-03, FRONTEND-001, FRONTEND-016. |
| NFR-04 Responsive UI | FRONTEND-001, FRONTEND-016. Responsive acceptance is tracked at task level. |
| NFR-05 Deterministic core coverage | FOUNDATION-008, TEST-003, INTEGRATION-006. The PRD proposes 85%. A deterministic-core coverage boundary and enforceable threshold still need agreement. |
| NFR-06 Critical tests | FND-07, TEST-003, INTEGRATION-006. |
| NFR-07 Critical security defects | SEC-13, SECURITY-007, DEVOPS-004, INTEGRATION-006. |
| NFR-08 Fabricated predictions | SAFE-01, SAFE-03, SAFE-08, SAFE-11, ENGINE-022, TEST-003. |
| NFR-09 Fabricated citations | SAFE-05, ENGINE-012, TEST-003. |
| NFR-10 Tenant isolation | FR-0103, SEC-03, SAFE-09, BACKEND-003, SECURITY-007. |
| NFR-11 Model provenance | FR-0502, FR-1101, FR-1302, SEC-11, MODEL-003, ENGINE-014, BACKEND-015. |
| NFR-12 Failure transparency | SAFE-01–SAFE-05, SAFE-07, SAFE-10–SAFE-11, FOUNDATION-003–005, ENGINE-022, TEST-003. |
| NFR-13 Reproducibility | NFR-07, FND-06–FND-07, FOUNDATION-007–008, DEVOPS-004. |
| NFR-14 Observability | NFR-05, FR-1101, ENGINE-024, BACKEND-015, DEVOPS-001. |
| NFR-15 Maintainability | FND-01–FND-02, NFR-08, FOUNDATION-001–002, FOUNDATION-008, INTEGRATION-001. |
| NFR-16 Data integrity | FND-06, SEC-03, SEC-09–SEC-10, FOUNDATION-006, BACKEND-003–004, BACKEND-009, DEVOPS-003. |
| NFR-17 Cancellation | FR-1102, BACKEND-008, INTEGRATION-002. |
| NFR-18 Compatibility | NFR-08, FND-02, FOUNDATION-002, INTEGRATION-001. |

## Cross-cutting acceptance

| PRD sections | Backlog and acceptance |
| --- | --- |
| §§4–5, 20–21, 27 Repository foundation, architecture and ownership | FOUNDATION-001–009 and the [ownership matrix](OWNERSHIP_MATRIX.md). Proposed technologies and service boundaries follow the accepted ADRs. |
| §§12–15 API, contracts, jobs and persistence | FOUNDATION-002, FOUNDATION-006, INTEGRATION-001–002, BACKEND-001–018 and BACKEND-020. Use the [versioned API contract](../api/openapi.yaml) and the [database schema](../database/DATABASE_SCHEMA.md) to reconcile proposed endpoints and tables. |
| §16 Frontend | FOUNDATION-004 and FRONTEND-001–018. Case-scoped PDF uploads, the PDF viewer, page navigation and zoom belong to FRONTEND-005. Upload validation uses BACKEND-006 and SECURITY-002. Extracted results, OCR warnings and source-linked highlighting also require BACKEND-011 and INTEGRATION-003. |
| §17 Safety and verification | SAFE-01–SAFE-12, SEC-12, ENGINE-012, ENGINE-018–020, ENGINE-022, SECURITY-006, TEST-003. |
| §18 Privacy and governance | SEC-01–SEC-13, BACKEND-001–006, SECURITY-001–007, DEVOPS-002–004. Deployment and processing policy decisions remain in [blockers](BLOCKERS.md). |
| §§22–23, 28–29 Milestones, testing, traceability and release | FOUNDATION-009, TEST-001–003, ENGINE-023 and INTEGRATION-001–007. Map exit gates through these tasks. PRD timeline estimates and proposed targets carry no implementation or verification status. |
| §§24–26, 30–31 Deployment, cost, risks and assumptions | DEVOPS-001–005, TEST-002, SECURITY-007, INTEGRATION-006–007 and the [blocker register](BLOCKERS.md). Budgets and timing targets remain subject to deployment and workload measurements. |
