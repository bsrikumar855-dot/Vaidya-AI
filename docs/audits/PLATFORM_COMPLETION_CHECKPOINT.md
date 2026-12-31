# Platform completion checkpoint

Baseline captured from the published platform revision `62b50d5` and the published `develop` revision `1e72c21`. This records the starting point for integration review. Task status and acceptance evidence continue to live in [the backlog](../development/MASTER_BACKLOG.md), [requirements traceability](../development/REQUIREMENTS_TRACEABILITY.md) and [implementation status](../development/IMPLEMENTATION_STATUS.md).

The combined worktree resolved both conflicts in merge commit `3d4c42f`. It preserves PR #11 and the intelligence changes from PR #13. The next commit adds audited archived-case restoration. [Endpoint coverage](API_ENDPOINT_COVERAGE.md) records 35 implemented operations out of 68 on the candidate. The V1 acceptance count stays at 7 of 51. Restoration closes a lifecycle gap within two partial tasks.

The restored-case operation uses existing case and audit storage. The pinned OpenAPI compatibility check found no breaking change against the published platform snapshot. The branch still needs hosted CI and owner review before integration into `develop`.

## V3 backlog proposal

**FHIR-compatible export.** Add a V3 platform task for exporting authorized, versioned reviewed reports with typed provenance once the owner approves the target FHIR profiles, interoperability scope and data-handling rules. Depend on versioned reports, clinician review, tenant isolation and the V2 release gate. Acceptance should require schema validation against the approved profiles, denial across workspaces, preservation of review and source provenance, and a synthetic round trip using a documented receiver. The PRD maps this gap in the [backlog map](../development/PRD_BACKLOG_MAP.md).

The named `Vaidya_AI_PRD_Audit_and_Remaining_Tasks.md` file was not found in the repository or supplied files. The [repository platform audit](PLATFORM_AUDIT_REPORT.md) and the historical figures in the implementation request were used to orient the review. The refreshed figures below come from the pinned revision and the [Master PRD v2.0](../product/source/Vaidya_AI_Master_PRD.pdf).

## Acceptance and API baseline

| Measure | Verified at the platform baseline |
| --- | --- |
| Codex-owned tasks | 54 total. Seven `WORKING`, 18 `PARTIAL`, 26 `NOT_STARTED`, three `DEFERRED`. |
| V1 completion | Seven of 51 Codex-owned V1 tasks are `WORKING` (13.7%). There are 44 open V1 tasks. Across all releases, seven of 54 are `WORKING` (13.0%). |
| Accepted Codex tasks | FOUNDATION-003, FOUNDATION-004, FOUNDATION-006, FOUNDATION-007, FOUNDATION-008, BACKEND-004 and FRONTEND-001. |
| Shared tasks | Eight total. One `WORKING`, six `NOT_STARTED` and one `DEFERRED`. |
| Canonical API | 34 of 67 operations `IMPLEMENTED`, with 33 `PLANNED`. FastAPI registers 34 API operations in the generated runtime OpenAPI schema. |
| Frontend route coverage | 18 product routes. One `WORKING`, eight `PARTIAL`, nine `SCAFFOLDED`. |
| Baseline verification | The [recorded fixture-backed checks](../development/IMPLEMENTATION_STATUS.md) report 499 Python tests passed, 169 JavaScript tests passed, 149 Python contract checks passed and 88 browser tests passed. Docker Compose, three live provider tests and two live Keycloak browser tests were skipped. |

Counts come from parsing `backlog.yaml` for `owner: codex` and counting OpenAPI HTTP method entries with `x-implementation-status`. Runtime coverage counts the same methods from `create_app().openapi()["paths"]`. The 135 proposed PRD operations need operation-level reconciliation. The ratio of implemented to canonical operations measures API coverage only.

The 18 partial Codex tasks are BACKEND-001, BACKEND-002, BACKEND-003, BACKEND-005, BACKEND-006, BACKEND-010, BACKEND-020, SECURITY-001, SECURITY-002, SECURITY-005, INTEGRATION-001, FRONTEND-002, FRONTEND-003, FRONTEND-004, FRONTEND-005, FRONTEND-006, FRONTEND-015 and DEVOPS-003.

## Frontend routes

| Route | Baseline status | Evidence or remaining scope |
| --- | --- | --- |
| `/` | WORKING | Public entry and capability states. |
| `/login` | PARTIAL | OIDC entry and error states. Live Keycloak browser evidence pending. |
| `/onboarding` | PARTIAL | Workspace creation, invitation acceptance and session controls. Persistent preferences and onboarding completion remain. |
| `/dashboard` | PARTIAL | Health, capabilities and session status. Case, activity, review and usage metrics remain. |
| `/cases` | PARTIAL | Tenant-scoped list, creation, pagination and filtering of loaded records. Full lifecycle and integrated findings remain. |
| `/cases/[id]` | PARTIAL | Read, edit, archive, restricted access, artifacts and erasure. Restoration, analyses and clinical workflows remain. |
| `/documents` | PARTIAL | Accepted case PDFs open in a protected viewer with page navigation, embedded text and bookmarks. Extraction, OCR and source highlighting require the analysis path. |
| `/imaging` | PARTIAL | Accepted case PNG and JPEG previews with zoom and protected original download. DICOM, model availability and overlays remain. |
| `/claims` | SCAFFOLDED | Capability state. Claim entry, evidence and verification remain. |
| `/research` | SCAFFOLDED | Capability state. Literature retrieval, evidence saving and comparison remain. |
| `/multimodal` | SCAFFOLDED | Capability state. Authorized artifact selection and relationships remain. |
| `/timeline` | SCAFFOLDED | Capability state. Persisted source-linked observations and compatible-unit trends remain. |
| `/evidence` | SCAFFOLDED | Capability state. Evidence graph queries and navigation remain. |
| `/workflows` | SCAFFOLDED | Capability state. Durable execution history, progress and cancellation remain. |
| `/reviews` | SCAFFOLDED | Capability state. Authorized reviewer queue, decisions and history remain. |
| `/reports` | SCAFFOLDED | Capability state. Versioned reports and PDF/JSON exports remain. |
| `/settings` | SCAFFOLDED | Capability state. Preferences and policy controls remain. |
| `/admin` | PARTIAL | Member management and invitations. Audit UI, policies and provider management remain. |

## Branches and hosted checks

| Branch or pull request | Revision and state | Check evidence |
| --- | --- | --- |
| [PR #10](https://github.com/bsrikumar855-dot/Vaidya-AI/pull/10) | Open; `integration/codex-platform` at `817cc68`, targets `develop`. PR #11 supersedes this checkpoint. | [CI #28 passed](https://github.com/bsrikumar855-dot/Vaidya-AI/actions/runs/52559656910). |
| [PR #11](https://github.com/bsrikumar855-dot/Vaidya-AI/pull/11) | Open; `integration/codex-platform-verified` at `cfca318`, targets `develop). Owner review requested. | [CI #30 passed](https://github.com/bsrikumar855-dot/Vaidya-AI/actions/runs/52562982594). |
| [PR #13](https://github.com/bsrikumar855-dot/Vaidya-AI/pull/13) | Merged into `develop` at `1e72c21`. | The PR reported seven passing checks. [Develop CI #36 passed](https://github.com/bsrikumar855-dot/Vaidya-AI/actions/runs/52670596342). |
| [Phase 2 branch](https://github.com/bsrikumar855-dot/Vaidya-AI/tree/feature/codex-phase2) | `62b50d5`, includes the PR #11 head. The inspected feature worktree was clean when the baseline was captured. | [No hosted workflow run was listed](https://github.com/bsrikumar855-dot/Vaidya-AI/actions?query=branch%3Afeature%2Fcodex-phase2). See the local evidence above. |
| [Main branch](https://github.com/bsrikumar855-dot/Vaidya-AI/tree/main) | `dba1d85`. Includes the master PRD upload. | Platform integration is directed to `develop`. |

The public open pull request list also included [Dependabot PR #9](https://github.com/bsrikumar855-dot/Vaidya-AI/pull/9). The reviewed CI links apply to the individual revisions shown. A combined revision requires fresh checks.

`git merge-base` found `a9d16c2` as the common ancestor of `62b50d5` and `1e72c21`. The branches have 13 platform-side and seven develop-side commits beyond that ancestor. The PR #11 head is already an ancestor of Phase 2. Comparing the PR #10 and PR #11 trees found differences in the Compose credential configuration, its entrypoint and its tests.

A dry-run merge with `git merge-tree --write-tree --name-only 62b50d5 1e72c21` reported two content conflicts in [TECH_STACK.md](../architecture/TECH_STACK.md) and the generated [requirements traceability matrix](../development/REQUIREMENTS_TRACEABILITY.md). The backlog source and Python lockfile auto-merged. Preserve the platform and intelligence additions to the stack document, verify the merged lockfile, and regenerate the derived backlog documents from the merged YAML. A single reviewable integration branch combining Phase 2 and current `develop` preserves both sets of commits. The proposed PR targets `develop` and supersedes the earlier platform checkpoints after review.

## Dependency order

1. Verify the integration branch against the full available suite, including API drift, migrations and protected resource access. Record hosted checks for the combined revision.
2. Continue independent platform work such as case lifecycle and administration. Preserve case-level permissions and audit event behavior as operations are added.
3. Keep BACKEND-007, BACKEND-008, BACKEND-009 and INTEGRATION-002 gated on [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) and the durable schema. The ADR remains proposed and requires the repository owner and both divisions to review. Its pending decisions include stable attempt identity, trace fields and result projection ownership.
4. Integrate document, imaging, claims and research slices after the approved persistence and engine interfaces are ready. Run the live identity, deployment, recovery and release gates on the integrated revision.
