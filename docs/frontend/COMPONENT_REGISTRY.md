# Component Registry

Owner: Codex. Look here before adding a component. Paths are relative to `frontend/src/components`.

## Existing

| Component | Path | Purpose |
| --- | --- | --- |
| `ResearchNotice` | `clinical/research-notice.tsx` | Research-use notice on every page. Not dismissible. |
| `Header`, `ThemeSwitch`, `Nav` | `shell/` | Application shell |
| `Logo` | `ui/logo.tsx` | Mark and name |
| `StatusBadge` | `ui/status-badge.tsx` | One capability's status in words. "Available" only when the backend says `available: true`. |
| `CapabilityList` | `ui/capability-list.tsx` | Capabilities a page needs, with the backend's reason |
| `CapabilityOverview` | `ui/capability-overview.tsx` | Available and registered counts by kind |
| `PlatformSummary` | `ui/platform-summary.tsx` | Readiness checks, or "Backend unreachable" |
| `DevelopmentPage` | `ui/development-page.tsx` | Body of a route that is not built |
| `EvidencePath` | `visualization/evidence-path.tsx` | The 13-stage flow with real availability |
| `Button` | `ui/button.tsx` | Native action button with primary and secondary styles and a safe default type |
| `TextField` | `ui/text-field.tsx` | Labelled text input with associated instructions and validation errors |
| `StatePanel` | `ui/state-panel.tsx` | Loading, empty, unavailable, failure and readiness messages |
| `FindingProvenance` | `clinical/finding-provenance.tsx` | Execution mode, review status, producer version, source artifacts and limitations from shared contracts |

## Planned

| Component | Folder | Contract it renders | First page |
| --- | --- | --- | --- |
| `CaseTable`, `CaseForm` | `features/cases` | ClinicalCase | `/cases` |
| `ArtifactUploader` | `features/cases` | Artifact, EngineError | `/cases/[id]` |
| `JobProgress` | `clinical` | JobStatus, JobEvent | `/cases/[id]` |
| `SourceLink` | `clinical` | SourceSpan | `/documents` |
| `ObservationRow` | `clinical` | ClinicalObservation | `/documents` |
| `LimitationList` | `clinical` | Limitation | every findings view |
| `ConfidenceNote` | `clinical` | Confidence, or nothing when null | every findings view |
| `ReviewState` | `clinical` | ReviewStatus | every findings view |
| `DocumentViewer` | `features/documents` | Artifact, SourceSpan | `/documents` |
| `ImageViewer`, `OverlayControls` | `features/imaging` | Artifact, ClinicalObservation | `/imaging` |
| `ClaimCard`, `EvidenceColumns` | `features/claims` | ClinicalClaim, VerificationResult, Citation | `/claims` |
| `PassageCard` | `features/research` | EvidenceChunk, EvidenceSource | `/research` |
| `ContradictionPanel` | `clinical` | Contradiction | `/multimodal` |
| `MeasurementTimeline` | `visualization` | ClinicalObservation | `/timeline` |
| `EvidenceGraph`, `GraphOutline` | `visualization` | graph nodes and edges | `/evidence` |
| `RunTree` | `features/workflows` | WorkflowRun, AgentRun, ModelRun | `/workflows` |
| `ReviewDecision` | `features/reviews` | ReviewRecord | `/reviews` |
| `ReportPreview` | `features/reports` | ClinicalReport | `/reports` |

Any component that shows a finding must also show its review state, limitations, execution mode and sources. If the space is too small for them, link to a view that has them rather than leaving them out.
