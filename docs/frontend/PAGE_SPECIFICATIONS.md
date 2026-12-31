# Page Specifications

Owner: Codex. All 18 routes, in navigation order. The route registry in code is `frontend/src/lib/routes.ts`; a test fails when routes and pages differ.

**Status:** every route renders. `/` is a working page. The other 17 are `SCAFFOLDED`: they show their purpose, "Not built yet" and the real capability status. The text below describes the target.

## Shared by every page

These apply on top of each table and are not repeated.

- API paths are relative to `/api/v1`; `…` stands for `/workspaces/{workspace_id}/cases/{case_id}`. The contract is [openapi.yaml](../api/openapi.yaml).
- Backend down: "Backend unreachable", every status unknown. Errors show the correlation id when there is one.
- Denied and missing items look the same.
- Any finding shows its review state, limitations, execution mode and sources.
- State vocabulary and wording: [UI_UX_SPECIFICATION.md](UI_UX_SPECIFICATION.md). Accessibility baseline: [ACCESSIBILITY.md](ACCESSIBILITY.md). Reduced motion removes all motion named below.
- Every page passes the e2e shell checks: one `h1`, notice present, no console error, no horizontal overflow on a phone.

## `/` Product entry

Module: —. Requirements: FND-03.

| Field | Specification |
| --- | --- |
| Purpose | Explain what the platform does, what it does not do, and how far it has been built. |
| Target user | Anyone, signed in or not. |
| Page architecture | Statement and rules on the left, the evidence path with live stage availability on the right. |
| Main components | `EvidencePath`, `ResearchNotice`, `Header` |
| Required data | Capability report |
| API dependencies | `GET /capabilities`, `GET /health/ready` (implemented) |
| User interactions | Open the workspace; change theme. |
| Navigation | Entry point. Leads to `/dashboard` now, to `/login` once accounts exist. |
| Loading | Server-rendered; no client loading state. |
| Empty | Not applicable: the content is fixed. |
| Error | Falls back to the shared error page. |
| Unavailable | Stage status reads "Unknown" and a sentence says the backend is unreachable. |
| Accessibility | The path is an ordered list whose stage status is text. |
| Animation | The path draws itself once. The only unprompted sequence in the product. |
| Responsive | One column below 1024 px; the path follows the text. |
| Acceptance criteria | Makes no claim about capabilities that do not exist; shows the research-use notice; renders with the backend down. |

## `/login` Sign in

Module: M01. Requirements: FR-0101, SEC-01.

| Field | Specification |
| --- | --- |
| Purpose | Sign in through the organization's identity provider. |
| Target user | All users without a session. |
| Page architecture | One centred column: provider button, reason for any previous sign-out, help link. |
| Main components | `SignInButton`, `SessionNotice` (planned) |
| Required data | Provider configuration, sign-out reason |
| API dependencies | `GET /auth/login`, `GET /auth/callback`, `GET /auth/session` (planned) |
| User interactions | Start the OIDC redirect. The product never collects a password. |
| Navigation | After sign-in, return to the requested same-origin page, else `/dashboard`; to `/onboarding` without a workspace. |
| Loading | Button shows "Opening sign-in" and is disabled during the redirect. |
| Empty | Not applicable. |
| Error | Failed or cancelled sign-in explains which and offers another attempt. No account-existence hints. |
| Unavailable | Identity provider not configured: says so and shows no button. This is today's state. |
| Accessibility | Focus starts on the heading; errors are announced. |
| Animation | None. |
| Responsive | Same single column at every width. |
| Acceptance criteria | No credential field exists; redirect targets outside the origin are refused; expiry and revocation return here with a reason. |

## `/onboarding` Set up a workspace

Module: M01. Requirements: FR-0102, FR-0103.

| Field | Specification |
| --- | --- |
| Purpose | Create a workspace, choose its data policy and invite members with a role. |
| Target user | Signed-in user without a workspace; owners setting up a second one. |
| Page architecture | Three steps in order: name, data policy, members. A summary precedes creation. |
| Main components | `StepForm`, `RolePicker`, `DataPolicyChoice` (planned) |
| Required data | Session, role definitions |
| API dependencies | `POST /workspaces`, `POST /workspaces/{workspace_id}/members` (planned) |
| User interactions | Move between steps without losing input; skip invitations. |
| Navigation | From `/login`; ends on `/dashboard` of the new workspace. |
| Loading | Submit button reports progress; the form stays visible. |
| Empty | Not applicable. |
| Error | Field errors beside fields plus a focused summary. A failed invitation does not undo the workspace. |
| Unavailable | Explains that workspaces cannot be created yet. |
| Accessibility | Step position is text ("Step 2 of 3"); each step has its own heading. |
| Animation | Step change uses `--motion-quick`. |
| Responsive | Single column; summary moves below the form on a phone. |
| Acceptance criteria | External providers are off by default; synthetic or de-identified data must be confirmed; each role states what it may do. |

## `/dashboard` Command center

Module: M02. Requirements: FR-0201.

| Field | Specification |
| --- | --- |
| Purpose | Show what needs attention and what the platform can do now. |
| Target user | Every workspace member; content follows the role. |
| Page architecture | Attention list (reviews, failed and abstained jobs) first, then running jobs and recent cases, then capability availability. |
| Main components | `AttentionList`, `JobProgress`, `CaseTable` (planned); `PlatformSummary`, `CapabilityOverview` (exist) |
| Required data | Reviews, jobs, cases, capabilities |
| API dependencies | `/workspaces/{workspace_id}/reviews`, `/workspaces/{workspace_id}/jobs`, `/workspaces/{workspace_id}/cases` (planned); `GET /capabilities` (implemented) |
| User interactions | Open an item; filter to own work. |
| Navigation | Default page after sign-in; every row links to its studio or case. |
| Loading | Each section loads on its own; no placeholder numbers. |
| Empty | New workspace: offers "Create a case". Each section says when it is empty. |
| Error | A failing section shows its own error; others stay usable. |
| Unavailable | Shows which services or capabilities are down. Counts come only from the backend. |
| Accessibility | Sections are landmarks; counts have text labels. |
| Animation | A job row changes state only on a real event. |
| Responsive | Sections stack in the order of urgency. |
| Acceptance criteria | Every number equals a count of real records; no trend, score or chart without data behind it. |

## `/cases` Cases

Module: M03. Requirements: FR-0301, FR-0302.

| Field | Specification |
| --- | --- |
| Purpose | Find, create and archive cases about synthetic or de-identified subjects. |
| Target user | Researchers and clinician reviewers; viewers read only. |
| Page architecture | Filter bar over a table; creation in a dialog. |
| Main components | `CaseTable`, `CaseForm` (planned) |
| Required data | ClinicalCase list with cursor pagination |
| API dependencies | `GET` and `POST` `/workspaces/{workspace_id}/cases` |
| User interactions | Search by title or pseudonym and filter by status across all authorized case pages. Sort loaded results, create or archive cases. |
| Navigation | Row opens `/cases/[id]`. Filters live in the URL as ids and states only. |
| Loading | Table header stays; one status line replaces rows. |
| Empty | No cases: explains data rules and offers "Create case". No match: offers to clear filters. |
| Error | Keeps filters and offers a retry. |
| Unavailable | Explains that case storage is not available. |
| Accessibility | Real table semantics, sortable headers with `aria-sort`; dialog traps and returns focus. |
| Animation | Shared title transition into the case. |
| Responsive | Below 768 px each row becomes a two-line list item. |
| Acceptance criteria | Never shows another workspace's cases; form warns against direct identifiers; viewers see no create or archive control and the API refuses them. |

## `/cases/[id]` Case

Module: M03. Requirements: FR-0301, FR-0302, FR-0901.

| Field | Specification |
| --- | --- |
| Purpose | Work through one case: files, analyses, findings, reviews and reports. |
| Target user | Members with access to the case. |
| Page architecture | Case header with status and data class; sections for files, analyses, findings, contradictions and reports. |
| Main components | `ArtifactUploader`, `JobProgress`, `ObservationRow`, `ContradictionPanel` (planned) |
| Required data | ClinicalCase, Artifact, JobStatus, ClinicalObservation, Contradiction, ClinicalReport |
| API dependencies | `/workspaces/{workspace_id}/cases/{case_id}` with `/artifacts`, `/analyses/*`, `/observations`, `/contradictions`, `/reports`; job events stream (planned) |
| User interactions | Upload, start an analysis, cancel a job, open an item in its studio, close the case. |
| Navigation | Hub of the case. Studios receive the case id and link back. |
| Loading | Header first, then each section independently. |
| Empty | No files: upload prompt with accepted types and limits. |
| Error | Rejected file shows its reason. Missing and forbidden cases give the same "not found" page. |
| Unavailable | Analyses that cannot run are listed with the backend's reason and cannot be started. |
| Accessibility | Upload works without drag and drop; job state changes are announced politely. |
| Animation | A stage fills when its event arrives. |
| Responsive | Sections become one column; header stays short. |
| Acceptance criteria | Each file shows validation, privacy and processing status; version conflicts are reported, not overwritten; completed is never worded as correct or approved. |

## `/documents` Document studio

Module: M04. Requirements: FR-0401 to FR-0405.

| Field | Specification |
| --- | --- |
| Purpose | Read a document next to its extracted values, each linked to its exact source. |
| Target user | Researchers and clinician reviewers. |
| Page architecture | Document pane with page list; extraction pane with measurements, entities and tables. |
| Main components | `DocumentViewer`, `ObservationRow`, `SourceLink`, `LimitationList` (planned) |
| Required data | Artifact, ClinicalObservation, ClinicalEntity |
| API dependencies | `/workspaces/{workspace_id}/artifacts/{artifact_id}/content`, `/workspaces/{workspace_id}/cases/{case_id}/observations`, `POST …/analyses/documents` (planned) |
| User interactions | Select a value to highlight its region, and the reverse; filter by category, assertion or readability; start analysis. |
| Navigation | From a case, a page link, an internal PDF bookmark or a paginated page list. The list displays printed labels when available. Shared links use physical page positions. A case opens its PDF list in Document Studio, where users with upload permission can submit a PDF for validation. Observation citations will carry the selected value ID in the URL. |
| Loading | Pages appear as they render; extraction shows job state. |
| Empty | No document chosen: pick one from the case. Nothing extracted: says so without implying a normal result. |
| Error | Damaged, password-protected and oversized PDFs explain the failure and how to proceed. A failed or timed-out preview can be retried through the authenticated download endpoint. |
| Unavailable | Document stays readable when extraction engines are down. |
| Accessibility | The viewer offers selectable embedded text for the current page and keyboard page navigation. Source highlights will include a textual page and quote. |
| Animation | Highlight outlines and scrolls into view. |
| Responsive | Below 1024 px a switch shows one pane at a time. |
| Acceptance criteria | Every value reaches its span; unreadable values show no number; negated and uncertain findings are worded as such; original and normalized units are both visible. |

## `/imaging` Imaging studio

Module: M05. Requirements: FR-0501 to FR-0507.

| Field | Specification |
| --- | --- |
| Purpose | View images with model observations, explanation maps and stated limitations. |
| Target user | Researchers and clinician reviewers. |
| Page architecture | Image canvas with tools; side panel with suitability, observations and model identity. |
| Main components | `ImageViewer`, `OverlayControls`, `ObservationRow`, `LimitationList` (planned) |
| Required data | Artifact, ClinicalObservation, ModelRun, ModelManifest |
| API dependencies | `/workspaces/{workspace_id}/artifacts/{artifact_id}/content`, `POST …/analyses/images`, `GET /models` (planned) |
| User interactions | Window/level, zoom, pan, reset, compare; toggle overlay and its opacity; start analysis. |
| Navigation | Accepted PNG and JPEG artifacts open from a case. Observation links will open review. |
| Loading | Image first; overlay and observations when ready. |
| Empty | No image chosen: pick one from the case. |
| Error | Undecodable image or failed run: reason, original image kept if possible. |
| Unavailable | No model: viewer works, analysis is disabled with the `MODEL_UNAVAILABLE` reason. V2 and V3 modalities are named as later releases. |
| Accessibility | All tools have buttons and keys; observations exist as text; the overlay never relies on red and green alone. |
| Animation | Overlay opacity only. |
| Responsive | Panel below the image under 1024 px; pinch zoom supported. |
| Acceptance criteria | Overlay is off by default and labelled with its method; model, version and limitations are visible beside observations; unsupported modality is refused; no diagnostic-display claim. |

## `/claims` Claim verification

Module: M06. Requirements: FR-0601 to FR-0603.

| Field | Specification |
| --- | --- |
| Purpose | Break a claim into checkable parts and test each against published evidence. |
| Target user | Researchers and clinician reviewers. |
| Page architecture | Claim entry; list of atomic claims; for the selected claim, supporting and contradicting evidence in equal columns. |
| Main components | `ClaimCard`, `EvidenceColumns`, `PassageCard`, `ReviewState` (planned) |
| Required data | ClinicalClaim, VerificationResult, Citation, EvidenceChunk, SafetyDecision |
| API dependencies | `POST …/analyses/claims`, `/workspaces/{workspace_id}/cases/{case_id}/claims`, `/workspaces/{workspace_id}/claims/{claim_id}/verification` (planned) |
| User interactions | Submit, select a claim, open a passage at its source, send to review. |
| Navigation | From a case or a finding; evidence opens in `/evidence`. |
| Loading | Atomic claims appear when decomposition finishes; job stage shown. |
| Empty | No claims yet: a short note on what makes a claim checkable. |
| Error | Submitted text is kept after a failure. |
| Unavailable | Verifier missing: claims stay "Unverified" and no verdict is shown (SAFE-07). |
| Accessibility | Verdict is text; columns have headings and equal reading order. |
| Animation | None beyond selection feedback. |
| Responsive | Columns stack with counts of both shown first. |
| Acceptance criteria | No verdict without citations; conflicting evidence always shows both sides; insufficient evidence is worded as abstention, not as refutation; generator and verifier runs are both named. |

## `/research` Research copilot

Module: M07. Requirements: FR-0701 to FR-0703.

| Field | Specification |
| --- | --- |
| Purpose | Ask a research question and get cited passages from approved sources. |
| Target user | Researchers and clinician reviewers. |
| Page architecture | Question box; answer built from cited statements; passage list beside it. |
| Main components | `QuestionForm`, `CitedAnswer`, `PassageCard` (planned) |
| Required data | EvidenceSource, EvidenceChunk, Citation, ClinicalClaim |
| API dependencies | `POST …/analyses/research`, job result and events (planned) |
| User interactions | Ask, filter by source, date or evidence tier, open the original publication, save a passage to the case. |
| Navigation | From a case; citations link to `/evidence`. |
| Loading | Shows the real stage: searching, ranking, verifying. |
| Empty | Nothing found: says that nothing was found and which sources were searched (SAFE-04). |
| Error | Names the source that failed and whether results are partial. |
| Unavailable | Lists sources that are not indexed. Never answers from model memory. |
| Accessibility | Citation markers are links with the source title as name. |
| Animation | Selecting a citation outlines its passage. |
| Responsive | Passages move below the answer. |
| Acceptance criteria | Each statement has a valid citation or is withheld; retracted or unknown-status sources are marked; passages without a redistribution licence show only the link. |

## `/multimodal` Multimodal workspace

Module: M08. Requirements: FR-0801, FR-0802.

| Field | Specification |
| --- | --- |
| Purpose | Link document, imaging and literature observations into candidate findings. |
| Target user | Clinician reviewers and researchers. |
| Page architecture | Candidate findings list; for the selected one, its observations grouped by modality, with contradictions. |
| Main components | `FindingCard`, `ModalityGroup`, `ContradictionPanel`, `ConfidenceNote` (planned) |
| Required data | ClinicalClaim, ClinicalObservation, Contradiction, SafetyDecision |
| API dependencies | `POST …/analyses/multimodal`, `/workspaces/{workspace_id}/cases/{case_id}/claims`, `…/contradictions` (planned) |
| User interactions | Choose inputs, run, inspect a finding, open any observation in its studio, send to review. |
| Navigation | From a case; to `/documents`, `/imaging`, `/evidence`, `/reviews`. |
| Loading | Job stage; earlier results stay visible and dated. |
| Empty | Fewer than two modalities: explains what is missing. |
| Error | Shows which stage failed and which inputs were used. |
| Unavailable | Names missing modalities; a partial result is labelled partial. |
| Accessibility | Relations are readable as a list, not only by position. |
| Animation | None beyond selection feedback. |
| Responsive | List, then detail as a separate step on a phone. |
| Acceptance criteria | Every source is preserved; findings are called candidates until reviewed; confidence is absent when null. |

## `/timeline` Timeline

Module: M09. Requirements: FR-0901, FR-0902.

| Field | Specification |
| --- | --- |
| Purpose | Compare observations over time where units and codes are comparable. |
| Target user | Clinician reviewers and researchers. |
| Page architecture | One row per comparable measurement on a shared time axis; a data table below. |
| Main components | `MeasurementTimeline`, `ObservationRow` (planned) |
| Required data | ClinicalObservation with `observed_at`, code and UCUM unit |
| API dependencies | `/workspaces/{workspace_id}/cases/{case_id}/timeline` (planned) |
| User interactions | Choose range and measurements; select a point to open its source. |
| Navigation | From a case; points open `/documents` or `/imaging`. |
| Loading | Axis appears with data, not before. |
| Empty | No dated observations: says that dates are missing, and lists undated items. |
| Error | Retry, with the table if only the chart fails. |
| Unavailable | Explains that normalization or longitudinal engines are missing. |
| Accessibility | The table is the full equivalent; points are reachable by keyboard. |
| Animation | None; values appear at once. |
| Responsive | Table first on a phone; chart scrolls inside its own region. |
| Acceptance criteria | Values with different units or codes are never joined by a line; gaps are not interpolated; reference ranges come from the source document; imaging comparison is labelled V2. |

## `/evidence` Evidence graph

Module: M10. Requirements: FR-1001, FR-1002.

| Field | Specification |
| --- | --- |
| Purpose | Trace a finding through observations, claims, citations and contradictions. |
| Target user | Researchers and clinician reviewers. |
| Page architecture | Graph canvas, outline of the same nodes, and a detail panel. |
| Main components | `EvidenceGraph`, `GraphOutline`, `ContradictionPanel` (planned) |
| Required data | Graph nodes and edges with contract ids |
| API dependencies | `/workspaces/{workspace_id}/cases/{case_id}/graph` (planned) |
| User interactions | Expand a node, filter by type, focus the path from finding to source, open an item. |
| Navigation | From any finding or citation; the focused node is in the URL by id. |
| Loading | Outline first, layout after. |
| Empty | No graph yet: explains that analyses create it. |
| Error | Outline remains if the canvas fails. |
| Unavailable | Explains that the graph engine is missing. |
| Accessibility | The outline gives the same information and actions as the canvas. |
| Animation | Neighbours settle from the expanded node. |
| Responsive | Outline is the default view on a phone. |
| Acceptance criteria | Each edge states its relation and origin; contradiction edges cannot be filtered out unnoticed; large graphs load by neighbourhood. |

## `/workflows` Execution observatory

Module: M11. Requirements: FR-1101, FR-1102, FR-1301.

| Field | Specification |
| --- | --- |
| Purpose | Inspect every workflow, agent, engine and model run. |
| Target user | Researchers and administrators. |
| Page architecture | Run list; for one run, the step tree with timing, cost, versions and errors. |
| Main components | `RunTree`, `JobProgress`, `EvidencePath` (planned use) |
| Required data | WorkflowRun, AgentRun, ModelRun, EngineResult, JobEvent |
| API dependencies | `/workspaces/{workspace_id}/jobs`, `/jobs/{job_id}/trace`, `/events`, `/cancellation` (planned) |
| User interactions | Filter by state, open a step, cancel a running job, copy the correlation id. |
| Navigation | From a job anywhere; links back to the case. |
| Loading | Tree fills from stored state, then from events. |
| Empty | No runs yet. |
| Error | Stream lost: says so, reconnects, and shows stored state meanwhile. |
| Unavailable | Steps that were unavailable are shown as such, not omitted. |
| Accessibility | Tree uses headings and lists; updates announced once per state. |
| Animation | Step state changes only on events. |
| Responsive | Tree indents less; details open as a page. |
| Acceptance criteria | No clinical content, prompts or secrets are shown; cost is measured, never estimated without a label; terminal states match the canonical state machine. |

## `/reviews` Reviews

Module: M12. Requirements: FR-1201, SAFE-12.

| Field | Specification |
| --- | --- |
| Purpose | Approve, reject or correct findings. |
| Target user | Clinician reviewers decide; others with access read. |
| Page architecture | Queue; review view with the finding, sources, contradictions, limitations and the decision bar. |
| Main components | `ReviewQueue`, `ReviewDecision`, `ReviewState`, `SourceLink` (planned) |
| Required data | ReviewRecord, ClinicalClaim, ClinicalObservation, Contradiction, SafetyDecision |
| API dependencies | `GET` and `POST` `/workspaces/{workspace_id}/reviews` (planned) |
| User interactions | Approve; reject or request a correction with a reason; correct a value beside its source. |
| Navigation | From `/dashboard` or a finding; next item follows a decision. |
| Loading | Queue count appears only when known. |
| Empty | Nothing to review. |
| Error | A decision that failed to save is clearly not saved and keeps its text. |
| Unavailable | Shows existing records read-only when reviewing is unavailable. |
| Accessibility | Decisions are separate labelled buttons; no single-key shortcut approves. |
| Animation | None. |
| Responsive | Sources open as a separate step; decision bar stays reachable. |
| Acceptance criteria | Only `clinician_reviewer` can decide; reasons are required for rejection and correction; changed subjects force a fresh look; records are never edited or deleted. |

## `/reports` Reports

Module: M12. Requirements: FR-1202.

| Field | Specification |
| --- | --- |
| Purpose | Assemble reviewed findings into versioned reports and export them. |
| Target user | Clinician reviewers and researchers; viewers read. |
| Page architecture | Report list by series; preview with sections, citations, limitations and version history. |
| Main components | `ReportPreview`, `VersionHistory`, `ReviewState` (planned) |
| Required data | ClinicalReport, Citation, ReviewRecord |
| API dependencies | `/workspaces/{workspace_id}/cases/{case_id}/reports`, `/workspaces/{workspace_id}/reports/{report_id}`, `/download` (planned) |
| User interactions | Generate, compare versions, submit for review, download PDF or JSON. |
| Navigation | From a case; citations open their source. |
| Loading | Generation is a job with its stages. |
| Empty | No reports: explains that reviewed findings are needed. |
| Error | Generation failure keeps the previous version. |
| Unavailable | Existing reports stay readable when generation is down. |
| Accessibility | Preview is structured HTML, not an image; the PDF must be tagged. |
| Animation | None. |
| Responsive | Preview reflows; history moves below. |
| Acceptance criteria | Disclaimer, limitations and review status appear in preview and every export; unresolved contradictions are listed; an unapproved report says so on every page. |

## `/settings` Settings

Module: M01. Requirements: FR-0101, NFR-03.

| Field | Specification |
| --- | --- |
| Purpose | Manage profile, sessions and display preferences. |
| Target user | Every signed-in user. |
| Page architecture | Sections for profile, display and sessions. |
| Main components | `ThemeSwitch` (exists); `SessionList` (planned) |
| Required data | Session, preferences |
| API dependencies | `GET` and `DELETE /auth/session` (planned) |
| User interactions | Change theme, end sessions. |
| Navigation | From the navigation. |
| Loading | Section by section. |
| Empty | Not applicable. |
| Error | Failed change returns to the saved value and says so. |
| Unavailable | Display preferences work without the backend. |
| Accessibility | Native controls with visible labels. |
| Animation | None. |
| Responsive | Single column. |
| Acceptance criteria | Identity fields owned by the provider are read-only; ending a session takes effect on its next request. |

## `/admin` Administration

Module: M01. Requirements: FR-0104, SEC-02, SEC-09.

| Field | Specification |
| --- | --- |
| Purpose | Manage members, data policy, providers, models and the audit log. |
| Target user | `owner` and `admin` only. |
| Page architecture | Sections for members, policy, providers and models, audit log. |
| Main components | `MemberTable`, `PolicyForm`, `AuditTable` (planned); `CapabilityList` (exists) |
| Required data | Members, policy, ModelManifest, AuditEvent |
| API dependencies | `/workspaces/{workspace_id}/members`, `/workspaces/{workspace_id}/admin/policy`, `/workspaces/{workspace_id}/admin/audit-events`, `GET /models` (planned) |
| User interactions | Invite, change role, remove, change policy, filter the log. |
| Navigation | Shown in navigation only to permitted roles once roles exist. |
| Loading | Section by section. |
| Empty | Audit filter without match: offers to clear it. |
| Error | Concurrent policy change is reported with the newer value. |
| Unavailable | Unavailable models list what is still unverified. |
| Accessibility | Tables with headers; destructive actions name the person or policy in the confirmation. |
| Animation | None. |
| Responsive | Tables become lists; policy editing stays possible. |
| Acceptance criteria | Other roles receive a refusal from the API, and it is audited; the last owner cannot be removed; allowing an external provider states which data classes leave the platform. |
