# PRD v2.0 API endpoint coverage

The platform baseline is `62b50d5` on `feature/codex-phase2`. The proposed combined revision adds the case restoration operation described below. Sources are [Master PRD v2.0 §12](../product/source/Vaidya_AI_Master_PRD.pdf), the [canonical OpenAPI contract](../api/openapi.yaml), the [master backlog](../development/MASTER_BACKLOG.md) and the [authorization matrix](../security/AUTHORIZATION_MATRIX.md). Both inventories omit the shared `/api/v1` prefix.

The PRD lists **135** operations. The platform baseline declared 67 operations with 34 implemented and 33 planned. The combined candidate declares **68** with **35 implemented** and **33 planned**. A mounted route may still have acceptance, live-service or deployment work outstanding.

**Equivalent** includes tenant scoping and HTTP design differences that preserve the main action. **Partial** identifies overlapping or candidate consolidation whose full semantics still need verification or implementation. **Gap** means the canonical contract defines no operation for that behavior. Several PRD rows can map to the same canonical operation.

The canonical table gives authentication, permissions, schema names and test references for each mapped operation. Session mutations also require CSRF protection where specified in OpenAPI. Tenant membership, ownership and restricted-case rules apply in addition to role permissions. Gap rows identify the expected scope. Permissions marked pending require a decision.

## PRD operations

**27** equivalent, implemented · **25** equivalent, planned · **38** gaps · **10** partial, implemented · **35** partial, planned.

### 12.1 Authentication and users

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /auth/login` | `startLogin` | Equivalent, implemented | FR-0101, SEC-01 | `BACKEND-001` | Public, OIDC state and PKCE |
| `GET /auth/callback` | `completeLogin` | Equivalent, implemented | FR-0101, SEC-01 | `BACKEND-001` | Public, OIDC state and PKCE |
| `POST /auth/logout` | `endSession` | Equivalent, implemented | FR-0101, SEC-01 | `BACKEND-001` | Current session. DELETE on the session resource revokes the current session. |
| `POST /auth/refresh` | — | Gap | FR-0101, SEC-01 | `BACKEND-001` | Session owner |
| `GET /auth/session` | `getSession` | Equivalent, implemented | FR-0101, SEC-01 | `BACKEND-001` | Current session |
| `GET /users/me` | `getSession` | Partial, implemented | FR-0104 | `FRONTEND-004` | Session owner. Session returns identity and memberships. Profile retrieval remains open. |
| `PATCH /users/me` | — | Gap | FR-0104 | `FRONTEND-004` | Session owner |

### 12.2 Workspaces

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /workspaces` | `createWorkspace` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | Authenticated user |
| `GET /workspaces` | `listWorkspaces` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | Authenticated user |
| `GET /workspaces/{id}` | `getWorkspace` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | workspace.read |
| `PATCH /workspaces/{id}` | `updateWorkspace` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | workspace.update |
| `DELETE /workspaces/{id}` | `deleteWorkspace` | Equivalent, planned | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | workspace.delete |
| `GET /workspaces/{id}/members` | `listMembers` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | member.read |
| `POST /workspaces/{id}/invitations` | `inviteMember` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | member.manage. Member POST creates the invitation. Recipient list and acceptance are separate operations. |
| `PATCH /workspaces/{id}/members/{user_id}` | `updateMember` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | member.manage |
| `DELETE /workspaces/{id}/members/{user_id}` | `removeMember` | Equivalent, implemented | FR-0102, FR-0104, SEC-02 | `BACKEND-002` | member.manage |
| `GET /workspaces/{id}/settings` | `getPolicy` | Partial, planned | FR-0104 | `BACKEND-010` | policy.manage. Policy covers a subset of settings. Workspace preferences need an agreed contract. |
| `PATCH /workspaces/{id}/settings` | `replacePolicy` | Partial, planned | FR-0104 | `BACKEND-010` | policy.manage. Canonical policy uses PUT. Workspace preferences need an agreed contract. |

### 12.3 Dashboard

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /dashboard/summary` | — | Gap | FR-0201, NFR-05 | `BACKEND-018` | Workspace membership |
| `GET /dashboard/activity` | — | Gap | FR-0201, NFR-05 | `BACKEND-018` | Workspace membership |
| `GET /dashboard/usage` | — | Gap | FR-0201, NFR-05 | `BACKEND-018` | Workspace membership |
| `GET /dashboard/review-summary` | — | Gap | FR-0201, NFR-05 | `BACKEND-018` | Workspace membership |

### 12.4 Cases

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /cases` | `createCase` | Equivalent, implemented | FR-0301, FR-0302, SEC-03 | `BACKEND-005` | case.create |
| `GET /cases` | `listCases` | Partial, implemented | FR-0301, FR-0302, SEC-03 | `BACKEND-005` | case.read. Title and pseudonym search and status filters run before cursor pagination. The server orders by creation time. Title sorting is available for loaded results. |
| `GET /cases/{id}` | `getCase` | Equivalent, implemented | FR-0301, FR-0302, SEC-03 | `BACKEND-005` | case.read |
| `PATCH /cases/{id}` | `updateCase` | Equivalent, implemented | FR-0301, FR-0302, SEC-03 | `BACKEND-005` | case.update |
| `DELETE /cases/{id}` | `eraseCase` | Equivalent, implemented | FR-0301, SEC-10 | `SECURITY-005` | case.erase |
| `POST /cases/{id}/archive` | `archiveCase` | Equivalent, implemented | FR-0301, FR-0302, SEC-03 | `BACKEND-005` | case.archive |
| `POST /cases/{id}/restore` | `restoreCase` | Equivalent, implemented on candidate | FR-0301 | `BACKEND-005` | Owner, admin or researcher with case ownership. Restoration reopens the case and preserves restrictions. |
| `GET /cases/{id}/observations` | `listObservations` | Equivalent, planned | FR-0401, FR-0404 | `BACKEND-011` | result.read |
| `GET /cases/{id}/analyses` | — | Gap | FR-1101 | `BACKEND-015` | trace.read |
| `GET /cases/{id}/contradictions` | `listContradictions` | Equivalent, planned | FR-1002 | `BACKEND-014` | result.read |
| `GET /cases/{id}/reports` | `listReports` | Equivalent, planned | FR-1202 | `BACKEND-017` | report.read |

### 12.5 Artifacts

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /cases/{id}/artifacts` | `uploadArtifact` | Equivalent, implemented | FR-0302, SEC-04, SEC-10 | `BACKEND-006` | artifact.upload |
| `GET /cases/{id}/artifacts` | `listArtifacts` | Equivalent, implemented | FR-0302, SEC-04, SEC-10 | `BACKEND-006` | artifact.read |
| `GET /artifacts/{id}` | `getArtifact` | Equivalent, implemented | FR-0302, SEC-04, SEC-10 | `BACKEND-006` | artifact.read |
| `GET /artifacts/{id}/download` | `downloadArtifact` | Equivalent, implemented | FR-0302, SEC-04, SEC-10 | `BACKEND-006` | artifact.read. The content route serves an authorized attachment. |
| `GET /artifacts/{id}/preview` | `downloadArtifact` | Partial, implemented | FR-0302, SEC-04, SEC-10 | `BACKEND-006` | artifact.read. The browser renders approved PDF, PNG and JPEG bytes from the protected content route. DICOM remains open. |
| `DELETE /artifacts/{id}` | `deleteArtifact` | Equivalent, implemented | FR-0302, SEC-10 | `SECURITY-005` | artifact.delete |
| `GET /artifacts/{id}/provenance` | `getArtifact` | Partial, implemented | FR-0302, SEC-04, SEC-10 | `BACKEND-006` | artifact.read. Artifact metadata includes provenance. Persisted analysis provenance remains open. |

### 12.6 Document intelligence

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /analysis/documents` | `analyzeDocuments` | Equivalent, planned | FR-0401–FR-0405 | `BACKEND-011` | analysis.submit |
| `GET /documents/{id}/extraction` | — | Gap | FR-0401–FR-0405 | `BACKEND-011` | result.read |
| `GET /documents/{id}/entities` | `listEntities` | Partial, planned | FR-0401–FR-0405 | `BACKEND-011` | result.read. Case-scoped entity records need document filtering or provenance matching. |
| `GET /documents/{id}/tables` | — | Gap | FR-0401–FR-0405 | `BACKEND-011` | result.read |
| `GET /documents/{id}/observations` | `listObservations` | Partial, planned | FR-0401–FR-0405 | `BACKEND-011` | result.read. Case-scoped observations need document filtering or provenance matching. |
| `GET /documents/{id}/highlights` | — | Gap | FR-0401–FR-0405 | `BACKEND-011` | result.read |

### 12.7 Medical imaging

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /analysis/images` | `analyzeImages` | Equivalent, planned | FR-0501–FR-0504 | `BACKEND-012` | analysis.submit |
| `GET /imaging/modalities` | `getCapabilities` | Partial, implemented | FND-04, FR-0501 | `FOUNDATION-003` | Public capability metadata. Capabilities report readiness. A dedicated supported modality inventory is open. |
| `GET /imaging/{id}/metadata` | `getArtifact` | Partial, implemented | FR-0302, FR-0501 | `BACKEND-006` | artifact.read. Artifact MIME type and size are available. Imaging-specific metadata is open. |
| `GET /imaging/{id}/findings` | `listObservations` | Partial, planned | FR-0501–FR-0504 | `BACKEND-012` | result.read. Case observations need imaging provenance or filtering. |
| `GET /imaging/{id}/explanations` | — | Gap | FR-0501–FR-0504 | `BACKEND-012` | result.read |
| `GET /imaging/{id}/overlays/{overlay_id}` | — | Gap | FR-0501–FR-0504 | `BACKEND-012` | result.read |

### 12.8 Claim verification

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /claims/verify` | `verifyClaim` | Equivalent, planned | FR-0601–FR-0603 | `BACKEND-013` | analysis.submit |
| `GET /claims` | `listClaims` | Equivalent, planned | FR-0601–FR-0603 | `BACKEND-013` | result.read |
| `GET /claims/{id}` | — | Gap | FR-0601–FR-0603 | `BACKEND-013` | result.read |
| `GET /claims/{id}/atomic-claims` | `getVerification` | Partial, planned | FR-0601–FR-0603 | `BACKEND-013` | result.read. Check atomic-claim coverage in the planned verification response. |
| `GET /claims/{id}/evidence` | `getVerification` | Partial, planned | FR-0601–FR-0603 | `BACKEND-013` | result.read. Check evidence links in the planned verification response. |
| `GET /claims/{id}/verdict` | `getVerification` | Partial, planned | FR-0601–FR-0603 | `BACKEND-013` | result.read. Canonical claim verification is an aggregate response. |
| `GET /claims/{id}/contradictions` | `listContradictions` | Partial, planned | FR-0601–FR-0603 | `BACKEND-013` | result.read. Case contradictions need claim-level filtering or provenance. |
| `POST /claims/{id}/reverify` | — | Gap | FR-0601–FR-0603 | `BACKEND-013` | result.read |

### 12.9 Medical research

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /research/search` | `startResearch` | Equivalent, planned | FR-0701–FR-0703 | `BACKEND-013` | analysis.submit |
| `GET /research/searches/{id}` | — | Gap | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access |
| `GET /research/publications/{id}` | `getEvidenceSource` | Partial, planned | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access. Source metadata might consolidate publication details after contract review. |
| `POST /research/compare` | — | Gap | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access. Publication comparison needs acceptance criteria. |
| `POST /research/summarize` | — | Gap | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access |
| `POST /research/saved` | — | Gap | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access. Saved evidence needs lifecycle and authorization criteria. |
| `GET /research/saved` | — | Gap | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access. Saved evidence needs lifecycle and authorization criteria. |
| `DELETE /research/saved/{id}` | — | Gap | FR-0701–FR-0703 | `BACKEND-013` | Case-scoped research access. Saved evidence needs lifecycle and authorization criteria. |

### 12.10 Knowledge management

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /knowledge/sources` | — | Gap | FR-0703 | `KNOWLEDGE-001` | Source registry policy pending. Intelligence source registry exists. Public administration API remains open. |
| `POST /knowledge/sources` | — | Gap | FR-0703 | `KNOWLEDGE-001` | Elevated source administration |
| `GET /knowledge/sources/{id}` | `getEvidenceSource` | Partial, planned | FR-0701, FR-0703, SEC-07 | `BACKEND-013` | Authorized source access. Evidence source records are scoped to an authorized workspace. |
| `POST /knowledge/ingest` | — | Gap | FR-0703 | `ENGINE-008` | Elevated ingestion access |
| `GET /knowledge/ingestions/{id}` | — | Gap | FR-0703 | `ENGINE-008` | Elevated ingestion access |
| `POST /knowledge/search` | `startResearch` | Partial, planned | FR-0701, FR-0703, SEC-07 | `BACKEND-013` | Authorized source access. Research submission is a candidate public entry point. Raw indexed search needs separate approval. |
| `GET /knowledge/chunks/{id}` | `getEvidenceChunk` | Equivalent, planned | FR-0701, FR-0703, SEC-07 | `BACKEND-013` | result.read |

### 12.11 Multimodal intelligence

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /analysis/multimodal` | `analyzeMultimodal` | Equivalent, planned | FR-0801 | `BACKEND-014` | analysis.submit |
| `GET /multimodal/{id}/findings` | `listObservations` | Partial, planned | FR-0801 | `BACKEND-014` | result.read. Observation payload needs multimodal provenance and result filtering. |
| `GET /multimodal/{id}/relationships` | `getEvidenceGraph` | Partial, planned | FR-0801 | `BACKEND-014` | result.read. Graph aggregation is a candidate for relationship consolidation. |
| `GET /multimodal/{id}/contradictions` | `listContradictions` | Partial, planned | FR-0801 | `BACKEND-014` | result.read. Case contradictions need workflow filtering or provenance. |

### 12.12 Longitudinal intelligence

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /analysis/longitudinal` | `analyzeTimeline` | Equivalent, planned | FR-0901 | `BACKEND-014` | analysis.submit |
| `GET /cases/{id}/timeline` | `getTimeline` | Equivalent, planned | FR-0901 | `BACKEND-014` | result.read |
| `GET /cases/{id}/trends` | `getTimeline` | Partial, planned | FR-0901 | `BACKEND-014` | result.read. Verify compatible units and trend fields in the timeline response. |
| `POST /cases/{id}/compare` | — | Gap | FR-0901 | `BACKEND-014` | result.read |

### 12.13 Evidence graph

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /cases/{id}/evidence` | `getEvidenceGraph` | Partial, planned | FR-1001, FR-1002 | `BACKEND-014` | graph.read. Graph aggregation may satisfy computed links. The record-list contract is open. |
| `GET /cases/{id}/evidence/graph` | `getEvidenceGraph` | Equivalent, planned | FR-1001, FR-1002 | `BACKEND-014` | graph.read |
| `GET /evidence/{id}` | `getEvidenceSource` | Partial, planned | FR-1001, FR-1002 | `BACKEND-014` | graph.read. Select source or chunk contract based on the evidence reference. |
| `GET /evidence/{id}/provenance` | `getEvidenceSource` | Partial, planned | FR-1001, FR-1002 | `BACKEND-014` | graph.read. Verify the planned response provenance fields. |
| `GET /graph/nodes/{id}` | `getEvidenceGraph` | Partial, planned | FR-1001, FR-1002 | `BACKEND-014` | graph.read. Case graph can carry node context. Individual reads need bounded scope. |
| `GET /graph/nodes/{id}/neighbors` | `getEvidenceGraph` | Partial, planned | FR-1001, FR-1002 | `BACKEND-014` | graph.read. Individual neighbor scope and query bounds remain open. |
| `POST /graph/query` | — | Gap | FR-1001, FR-1002 | `BACKEND-014` | graph.read |

### 12.14 Jobs

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /jobs` | `listJobs` | Equivalent, planned | FR-1101, NFR-02 | `BACKEND-007` | job.read |
| `GET /jobs/{id}` | `getJob` | Equivalent, planned | FR-1101, NFR-02 | `BACKEND-007` | job.read |
| `GET /jobs/{id}/events` | `streamJobEvents` | Equivalent, planned | FR-1102, NFR-02, NFR-04 | `BACKEND-008` | job.read |
| `GET /jobs/{id}/result` | — | Gap | FR-1101, NFR-02 | `BACKEND-007` | result.read. Persisted, authorized results need a read contract. |
| `POST /jobs/{id}/cancel` | `cancelJob` | Equivalent, planned | FR-1102, NFR-02, NFR-04 | `BACKEND-008` | job.cancel. Canonical POST uses the cancellation resource. |
| `POST /jobs/{id}/retry` | — | Gap | FR-1101, NFR-04 | `BACKEND-007` | Retry policy pending |

### 12.15 Workflows and observability

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /workflows` | — | Gap | FR-1101, NFR-05 | `BACKEND-015` | trace.read |
| `GET /runs` | `listJobs` | Partial, planned | FR-1101, NFR-05 | `BACKEND-015` | trace.read. Job records are candidates for run listing. Attempt-level listing is open. |
| `GET /runs/{id}` | `getJob` | Partial, planned | FR-1101, NFR-05 | `BACKEND-015` | trace.read. Runner attempt details need a separate view or expanded job summary. |
| `GET /runs/{id}/trace` | `getExecutionTrace` | Equivalent, planned | FR-1101, NFR-05 | `BACKEND-015` | trace.read. Canonical trace is job-scoped. |
| `GET /runs/{id}/agents` | `getExecutionTrace` | Partial, planned | FR-1101, NFR-05 | `BACKEND-015` | trace.read. Verify agent breakdown in the sanitized trace. |
| `GET /runs/{id}/engines` | `getExecutionTrace` | Partial, planned | FR-1101, NFR-05 | `BACKEND-015` | trace.read. Verify engine breakdown in the sanitized trace. |
| `GET /runs/{id}/metrics` | `getExecutionTrace` | Partial, planned | FR-1101, NFR-05 | `BACKEND-015` | trace.read. Verify usage, timing and cost in the sanitized trace. |

### 12.16 Human review

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /reviews` | `listReviews` | Equivalent, planned | FR-1201, SAFE-12 | `BACKEND-016` | review.read |
| `GET /reviews/{id}` | — | Gap | FR-1201, SAFE-12 | `BACKEND-016` | review.read |
| `POST /reviews/{id}/approve` | `createReview` | Partial, planned | FR-1201, SAFE-12 | `BACKEND-016` | review.decide. One decision endpoint can carry the action and exact finding version. |
| `POST /reviews/{id}/reject` | `createReview` | Partial, planned | FR-1201, SAFE-12 | `BACKEND-016` | review.decide. One decision endpoint can carry the action and exact finding version. |
| `POST /reviews/{id}/correct` | `createReview` | Partial, planned | FR-1201, SAFE-12 | `BACKEND-016` | review.decide. Correction must preserve immutable history and exact finding lineage. |
| `GET /reviews/{id}/history` | — | Gap | FR-1201, SAFE-12 | `BACKEND-016` | review.read |

### 12.17 Reports

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `POST /reports` | `generateReport` | Equivalent, planned | FR-1202, SAFE-12 | `BACKEND-017` | report.generate |
| `GET /reports` | `listReports` | Partial, planned | FR-1202, SAFE-12 | `BACKEND-017` | report.read. Canonical report listing is case-scoped. A workspace-wide view is open. |
| `GET /reports/{id}` | `getReport` | Equivalent, planned | FR-1202, SAFE-12 | `BACKEND-017` | report.read |
| `GET /reports/{id}/preview` | `getReport` | Partial, planned | FR-1202, SAFE-12 | `BACKEND-017` | report.read. Metadata is a preview candidate. Verify content and review state. |
| `GET /reports/{id}/versions` | — | Gap | FR-1202, SAFE-12 | `BACKEND-017` | report.read |
| `GET /reports/{id}/download` | `downloadReport` | Equivalent, planned | FR-1202, SAFE-12 | `BACKEND-017` | report.export. Canonical download selects an export format. |
| `POST /reports/{id}/regenerate` | `generateReport` | Partial, planned | FR-1202, SAFE-12 | `BACKEND-017` | report.read. Regeneration needs explicit version and lineage behavior. |
| `DELETE /reports/{id}` | — | Gap | FR-1202, SEC-10 | `SECURITY-005` | Report deletion policy pending |

### 12.18 Models and engines

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /models` | `listModels` | Equivalent, planned | FR-0502, FR-1101, FR-1302 | `BACKEND-015` | registry.read |
| `GET /models/{id}` | `getModel` | Equivalent, planned | FR-0502, FR-1101, FR-1302 | `BACKEND-015` | registry.read |
| `GET /models/{id}/readiness` | `getModel` | Partial, planned | FR-0502, FR-1101, FR-1302 | `BACKEND-015` | registry.read. Verify readiness in the planned model response. |
| `GET /models/{id}/evaluations` | — | Gap | NFR-06 | `ENGINE-023` | registry.read |
| `GET /engines` | `getCapabilities` | Partial, implemented | FR-0502, FR-1101, FR-1302 | `BACKEND-015` | registry.read. Capabilities include engine status. Dedicated registry coverage is open. |
| `GET /engines/{id}/readiness` | `getCapabilities` | Partial, implemented | FR-0502, FR-1101, FR-1302 | `BACKEND-015` | registry.read. Deployment readiness only partially covers per-engine readiness. |
| `GET /agents` | `getCapabilities` | Partial, implemented | FR-0502, FR-1101, FR-1302 | `BACKEND-015` | registry.read. Capabilities include agent status. Dedicated registry coverage is open. |

### 12.19 System and administration

| PRD operation | Canonical operation | Match and status | Requirements | Accountable task | Permission and scope |
| --- | --- | --- | --- | --- | --- |
| `GET /health/live` | `getLiveness` | Equivalent, implemented | FND-04 | `FOUNDATION-003` | Public |
| `GET /health/ready` | `getReadiness` | Equivalent, implemented | FND-04 | `FOUNDATION-003` | Public |
| `GET /health/capabilities` | `getCapabilities` | Equivalent, implemented | FND-04, FND-05 | `FOUNDATION-003` | Public. Canonical path is /capabilities. |
| `GET /system/version` | — | Gap | FND-04 | `FOUNDATION-003` | Public status metadata proposed |
| `GET /admin/audit-events` | `listAuditEvents` | Equivalent, implemented | SEC-09 | `BACKEND-004` | audit.read |
| `GET /admin/providers` | `getPolicy` | Partial, planned | FND-04, FR-0104, SEC-09 | `BACKEND-010` | Scoped administrator. Policy may expose redacted settings. Provider configuration remains open. |
| `PATCH /admin/providers/{id}` | `replacePolicy` | Partial, planned | FND-04, FR-0104, SEC-09 | `BACKEND-010` | Scoped administrator. Provider update authorization and audited configuration remain open. |
| `GET /admin/system-status` | `getReadiness` | Partial, implemented | FND-04, FR-0104, SEC-09 | `BACKEND-010` | Scoped administrator. Health readiness gives dependency status. An admin operations view is open. |
| `GET /admin/usage` | — | Gap | FR-0201, NFR-05 | `BACKEND-018` | Scoped administrator |
| `GET /admin/evaluations` | — | Gap | NFR-06 | `ENGINE-023` | Scoped administrator |
| `POST /admin/evaluations` | — | Gap | NFR-06 | `ENGINE-023` | Scoped administrator |

## Canonical operations

[Contract parity](../../tests/contract/test_openapi.py) checks the operation status markers, route set and contract references. Backend links identify applicable behavior suites. Full runtime and deployment acceptance is tracked in [implementation status](../development/IMPLEMENTATION_STATUS.md). For parameters, security details, statuses and error envelopes, use the canonical OpenAPI contract.

| Operation ID | Method and path | Status | Authentication and permission | Requirements | Request body → success response | Test suite |
| --- | --- | --- | --- | --- | --- | --- |
| `getLiveness` | `GET /health/live` | Implemented | Public · Public | FND-04 | — → 200 Liveness | [Platform API](../../backend/tests/test_platform_api.py) |
| `getReadiness` | `GET /health/ready` | Implemented | Public · Public | FND-04 | — → 200 Readiness | [Platform API](../../backend/tests/test_platform_api.py) |
| `getCapabilities` | `GET /capabilities` | Implemented | Public · Public | FND-04, FND-05 | — → 200 Capabilities | [Platform API](../../backend/tests/test_platform_api.py) |
| `startLogin` | `GET /auth/login` | Implemented | Public · Public, OIDC state and PKCE | FR-0101, SEC-01, SEC-05 | — → 303 — | [OIDC](../../backend/tests/test_oidc.py) |
| `completeLogin` | `GET /auth/callback` | Implemented | Public · Public, OIDC state and PKCE | FR-0101, SEC-01, SEC-05 | — → 303 — | [OIDC](../../backend/tests/test_oidc.py) |
| `getSession` | `GET /auth/session` | Implemented | Session · Current session | FR-0101 | — → 200 Session | [OIDC](../../backend/tests/test_oidc.py) |
| `endSession` | `DELETE /auth/session` | Implemented | Session · Current session | FR-0101 | — → 204 — | [OIDC](../../backend/tests/test_oidc.py) |
| `listWorkspaceInvitations` | `GET /auth/invitations` | Implemented · no PRD row | Session · Current session | FR-0102 | — → 200 object | [Access](../../backend/tests/test_workspace_access.py) |
| `acceptWorkspaceInvitation` | `POST /auth/invitations/{invitation_id}/accept` | Implemented · no PRD row | Session · Invitation identity match | FR-0102 | — → 204 — | [Access](../../backend/tests/test_workspace_access.py) |
| `listWorkspaces` | `GET /workspaces` | Implemented | Session · Authenticated user | FR-0102 | — → 200 object | [Workspace](../../backend/tests/test_workspaces.py) |
| `createWorkspace` | `POST /workspaces` | Implemented | Session · Authenticated user | FR-0102 | WorkspaceCreate → 201 Workspace | [Workspace](../../backend/tests/test_workspaces.py) |
| `getWorkspace` | `GET /workspaces/{workspace_id}` | Implemented | Session · workspace.read | FR-0102, FR-0103 | — → 200 Workspace | [Workspace](../../backend/tests/test_workspaces.py) |
| `updateWorkspace` | `PATCH /workspaces/{workspace_id}` | Implemented | Session · workspace.update | FR-0102 | WorkspaceCreate → 200 Workspace | [Workspace](../../backend/tests/test_workspaces.py) |
| `deleteWorkspace` | `DELETE /workspaces/{workspace_id}` | Planned | Session · workspace.delete | FR-0102, SEC-10 | — → 204 — | Contract only |
| `listMembers` | `GET /workspaces/{workspace_id}/members` | Implemented | Session · member.read | FR-0104 | — → 200 object | [Access](../../backend/tests/test_workspace_access.py) |
| `inviteMember` | `POST /workspaces/{workspace_id}/members` | Implemented | Session · member.manage | FR-0102, FR-0104 | MemberInvite → 201 Member | [Access](../../backend/tests/test_workspace_access.py) |
| `updateMember` | `PATCH /workspaces/{workspace_id}/members/{user_id}` | Implemented | Session · member.manage | FR-0104 | MemberUpdate → 200 Member | [Access](../../backend/tests/test_workspace_access.py) |
| `removeMember` | `DELETE /workspaces/{workspace_id}/members/{user_id}` | Implemented | Session · member.manage | FR-0104 | — → 204 — | [Access](../../backend/tests/test_workspace_access.py) |
| `listCases` | `GET /workspaces/{workspace_id}/cases` | Implemented | Session · case.read | FR-0301, FR-0201 | — → 200 object | [Case](../../backend/tests/test_cases.py) |
| `createCase` | `POST /workspaces/{workspace_id}/cases` | Implemented | Session · case.create | FR-0301 | CaseCreate → 201 ClinicalCase | [Case](../../backend/tests/test_cases.py) |
| `getCase` | `GET /workspaces/{workspace_id}/cases/{case_id}` | Implemented | Session · case.read | FR-0301 | — → 200 ClinicalCase | [Case](../../backend/tests/test_cases.py) |
| `updateCase` | `PATCH /workspaces/{workspace_id}/cases/{case_id}` | Implemented | Session · case.update | FR-0301 | CaseUpdate → 200 ClinicalCase | [Case](../../backend/tests/test_cases.py) |
| `eraseCase` | `DELETE /workspaces/{workspace_id}/cases/{case_id}` | Implemented | Session · case.erase | SEC-10 | — → 202 — | [Artifacts](../../backend/tests/test_artifacts.py) |
| `getCaseLegalHold` | `GET /workspaces/{workspace_id}/cases/{case_id}/legal-hold` | Implemented · no PRD row | Session · case.hold.read | SEC-10 | — → 200 boolean | [Artifacts](../../backend/tests/test_artifacts.py) |
| `setCaseLegalHold` | `PUT /workspaces/{workspace_id}/cases/{case_id}/legal-hold` | Implemented · no PRD row | Session · case.hold.change | SEC-10 | — → 204 — | [Artifacts](../../backend/tests/test_artifacts.py) |
| `releaseCaseLegalHold` | `DELETE /workspaces/{workspace_id}/cases/{case_id}/legal-hold` | Implemented · no PRD row | Session · case.hold.change | SEC-10 | — → 204 — | [Artifacts](../../backend/tests/test_artifacts.py) |
| `listArtifacts` | `GET /workspaces/{workspace_id}/cases/{case_id}/artifacts` | Implemented | Session · artifact.read | FR-0302 | — → 200 object | [Artifacts](../../backend/tests/test_artifacts.py) |
| `uploadArtifact` | `POST /workspaces/{workspace_id}/cases/{case_id}/artifacts` | Implemented | Session · artifact.upload | FR-0302, SEC-04 | ArtifactUpload → 201 Artifact | [Artifacts](../../backend/tests/test_artifacts.py) |
| `getArtifact` | `GET /workspaces/{workspace_id}/artifacts/{artifact_id}` | Implemented | Session · artifact.read | FR-0302 | — → 200 Artifact | [Artifacts](../../backend/tests/test_artifacts.py) |
| `deleteArtifact` | `DELETE /workspaces/{workspace_id}/artifacts/{artifact_id}` | Implemented | Session · artifact.delete | FR-0302, SEC-10 | — → 202 — | [Artifacts](../../backend/tests/test_artifacts.py) |
| `downloadArtifact` | `GET /workspaces/{workspace_id}/artifacts/{artifact_id}/content` | Implemented | Session · artifact.read | FR-0405, FR-0504 | — → 200 Binary | [Artifacts](../../backend/tests/test_artifacts.py) |
| `analyzeDocuments` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/documents` | Planned | Session · analysis.submit | FR-0401, FR-0402, FR-0403, FR-0404, NFR-02 | DocumentAnalysis → 202 JobStatus | Contract only |
| `analyzeImages` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/images` | Planned | Session · analysis.submit | FR-0501, FR-0502, FR-0503, SAFE-01, SAFE-02, NFR-02 | ImageAnalysis → 202 JobStatus | Contract only |
| `analyzeMultimodal` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/multimodal` | Planned | Session · analysis.submit | FR-0801, NFR-02 | MultimodalAnalysis → 202 JobStatus | Contract only |
| `verifyClaim` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/claims` | Planned | Session · analysis.submit | FR-0601, FR-0602, FR-0603, SAFE-04, SAFE-07, NFR-02 | ClaimAnalysis → 202 JobStatus | Contract only |
| `startResearch` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/research` | Planned | Session · analysis.submit | FR-0701, FR-0702, SAFE-04, SAFE-05, NFR-02 | ResearchAnalysis → 202 JobStatus | Contract only |
| `listObservations` | `GET /workspaces/{workspace_id}/cases/{case_id}/observations` | Planned | Session · result.read | FR-0403, FR-0404, FR-0502 | — → 200 object | Contract only |
| `listClaims` | `GET /workspaces/{workspace_id}/cases/{case_id}/claims` | Planned | Session · result.read | FR-0602 | — → 200 object | Contract only |
| `getVerification` | `GET /workspaces/{workspace_id}/claims/{claim_id}/verification` | Planned | Session · result.read | FR-0603 | — → 200 VerificationResult | Contract only |
| `listContradictions` | `GET /workspaces/{workspace_id}/cases/{case_id}/contradictions` | Planned | Session · result.read | FR-1002, SAFE-06 | — → 200 object | Contract only |
| `getTimeline` | `GET /workspaces/{workspace_id}/cases/{case_id}/timeline` | Planned | Session · result.read | FR-0901 | — → 200 object | Contract only |
| `getEvidenceGraph` | `GET /workspaces/{workspace_id}/cases/{case_id}/graph` | Planned | Session · graph.read | FR-1001 | — → 200 EvidenceGraph | Contract only |
| `listJobs` | `GET /workspaces/{workspace_id}/jobs` | Planned | Session · job.read | FR-0201, FR-1101 | — → 200 object | Contract only |
| `getJob` | `GET /workspaces/{workspace_id}/jobs/{job_id}` | Planned | Session · job.read | FR-1102 | — → 200 JobStatus | Contract only |
| `streamJobEvents` | `GET /workspaces/{workspace_id}/jobs/{job_id}/events` | Planned | Session · job.read | FR-1102 | — → 200 string | Contract only |
| `cancelJob` | `POST /workspaces/{workspace_id}/jobs/{job_id}/cancellation` | Planned | Session · job.cancel | FR-1102 | — → 202 JobStatus | Contract only |
| `getExecutionTrace` | `GET /workspaces/{workspace_id}/jobs/{job_id}/trace` | Planned | Session · trace.read | FR-1101 | — → 200 ExecutionTrace | Contract only |
| `listModels` | `GET /models` | Planned | Session · registry.read | FR-1101, FR-0502 | — → 200 object | Contract only |
| `getModel` | `GET /models/{model_id}` | Planned | Session · registry.read | FR-1101 | — → 200 ModelManifest | Contract only |
| `listReviews` | `GET /workspaces/{workspace_id}/reviews` | Planned | Session · review.read | FR-1201 | — → 200 object | Contract only |
| `createReview` | `POST /workspaces/{workspace_id}/reviews` | Planned | Session · review.decide | FR-1201, SAFE-12 | ReviewCreate → 201 ReviewRecord | Contract only |
| `listReports` | `GET /workspaces/{workspace_id}/cases/{case_id}/reports` | Planned | Session · report.read | FR-1202 | — → 200 object | Contract only |
| `generateReport` | `POST /workspaces/{workspace_id}/cases/{case_id}/reports` | Planned | Session · report.generate | FR-1202, NFR-02 | ReportCreate → 202 JobStatus | Contract only |
| `getReport` | `GET /workspaces/{workspace_id}/reports/{report_id}` | Planned | Session · report.read | FR-1202 | — → 200 ClinicalReport | Contract only |
| `downloadReport` | `GET /workspaces/{workspace_id}/reports/{report_id}/download` | Planned | Session · report.export | FR-1202, SAFE-12 | — → 200 Binary, ClinicalReport | Contract only |
| `listAuditEvents` | `GET /workspaces/{workspace_id}/admin/audit-events` | Implemented | Session · audit.read | SEC-09 | — → 200 object | [Workspace](../../backend/tests/test_workspaces.py) |
| `getPolicy` | `GET /workspaces/{workspace_id}/admin/policy` | Planned | Session · policy.manage | FR-0104, SEC-07 | — → 200 WorkspacePolicy | Contract only |
| `replacePolicy` | `PUT /workspaces/{workspace_id}/admin/policy` | Planned | Session · policy.manage | FR-0104, FR-1302, SEC-07 | WorkspacePolicy → 200 WorkspacePolicy | Contract only |
| `listEntities` | `GET /workspaces/{workspace_id}/cases/{case_id}/entities` | Planned | Session · result.read | FR-0403 | — → 200 object | Contract only |
| `listSafetyDecisions` | `GET /workspaces/{workspace_id}/cases/{case_id}/safety-decisions` | Planned · no PRD row | Session · result.read | SAFE-12, FR-1101 | — → 200 object | Contract only |
| `getEvidenceSource` | `GET /workspaces/{workspace_id}/evidence-sources/{source_id}` | Planned | Session · result.read | FR-0702, FR-0703 | — → 200 EvidenceSource | Contract only |
| `getEvidenceChunk` | `GET /workspaces/{workspace_id}/evidence-chunks/{chunk_id}` | Planned | Session · result.read | FR-0702 | — → 200 EvidenceChunk | Contract only |
| `getCaseAccess` | `GET /workspaces/{workspace_id}/cases/{case_id}/access` | Implemented · no PRD row | Session · case.access.manage | SEC-03 | — → 200 CaseAccess | [Access](../../backend/tests/test_workspace_access.py) |
| `replaceCaseAccess` | `PUT /workspaces/{workspace_id}/cases/{case_id}/access` | Implemented · no PRD row | Session · case.access.manage | SEC-03 | CaseAccess → 200 CaseAccess | [Access](../../backend/tests/test_workspace_access.py) |
| `archiveCase` | `POST /workspaces/{workspace_id}/cases/{case_id}/archive` | Implemented | Session · case.archive | FR-0301 | — → 200 ClinicalCase | [Case](../../backend/tests/test_cases.py) |
| `restoreCase` | `POST /workspaces/{workspace_id}/cases/{case_id}/restore` | Implemented on candidate | Session · owner, admin or researcher with case ownership · CSRF and If-Match required | FR-0301 | — → 200 ClinicalCase with new ETag | [Case lifecycle and isolation](../../backend/tests/test_cases.py) |
| `analyzeTimeline` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/timeline` | Planned | Session · analysis.submit | FR-0901, NFR-02 | CaseAnalysis → 202 JobStatus | Contract only |
| `buildEvidenceGraph` | `POST /workspaces/{workspace_id}/cases/{case_id}/analyses/graph` | Planned · no PRD row | Session · analysis.submit | FR-1001, NFR-02 | CaseAnalysis → 202 JobStatus | Contract only |

## Integration priorities

- Preserve the tenant-scoped authorization, case and artifact routes as the stable base. Consolidate proposed routes when their authorization and response semantics are preserved.
- Keep job submission, leasing, SSE replay, result persistence and worker integration gated on [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) and the approved schema. Confirm missing result reads and retry behavior before integrating dependent clients.
- Preserve separate review decision authorization and exact version history. Review, report and graph consolidation need dedicated acceptance and integration tests.
- Track workspace preferences, model and provider administration, publication comparison and saved evidence through the [PRD backlog map](../development/PRD_BACKLOG_MAP.md).
