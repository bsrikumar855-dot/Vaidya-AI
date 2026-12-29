# Initial Repository Audit

Performed 2026-12-29, before any change, on branch `claude/vibrant-dirac-xr04ec` at commit `f53645d`.

## Current repository state

| Check | Finding |
| --- | --- |
| Remote | `https://github.com/bsrikumar855-dot/Vaidya-AI` (confirmed target) |
| Visibility | Public |
| Default branch | `main`; `claude/vibrant-dirac-xr04ec` pointed at the same commit |
| History | Two commits: `14692ca` "Initial commit", `f53645d` "Update README.md" |
| Files | `README.md` only (14 bytes) |
| Uncommitted changes | None |
| Pull requests | None |
| Licence | None |

The repository was effectively empty.

## Existing implementation, architecture and dependencies

None. There was no code, configuration, `AGENTS.md`, `CLAUDE.md`, framework or lock file, so there was nothing to conflict with or preserve beyond the README.

## Missing requirements

- **No PRD exists** in the repository or the working environment. The [Phase 0 master brief](../product/source/PHASE_0_MASTER_BRIEF.md) is the provisional baseline. A fuller PRD, if one exists, has not been reconciled.
- The brief gives no numeric performance, quality or accuracy targets. Values added in Phase 0 are marked as proposals.
- The brief does not say who the clinical reviewers are, which regions or regulations apply, or how long data must be kept.

## Potential conflicts

| Conflict | Resolution |
| --- | --- |
| The brief asks for branch `chore/phase-0-foundation`; the hosted session may push only to `claude/vibrant-dirac-xr04ec` | Work done on the permitted branch; the owner can rename or merge it |
| The brief asks for one canonical schema plus Python and TypeScript types | JSON Schema is canonical; both languages are generated ([ADR-0005](../decisions/ADR-0005-shared-contracts.md)) |
| The proposed tree has no root workspace files, but `backend` needs `intelligence` and `frontend` needs `packages` | Root `pyproject.toml`, `uv.lock`, `package.json` and `package-lock.json` added ([ADR-0020](../decisions/ADR-0020-workspace-tooling.md)) |

## Technical risks

| Risk | Evidence |
| --- | --- |
| MinIO is no longer a viable default | `docker pull minio/minio` failed; the community project is archived. SeaweedFS selected ([ADR-0019](../decisions/ADR-0019-object-storage.md)) |
| TypeScript 7 breaks linting | `typescript-eslint` 8.79 requires TypeScript `<6.1.0`; pinned to 6.0.x |
| medspaCy publishes no wheel for its current release | PyPI metadata shows a source distribution only; installation on Python 3.11 is unverified |
| ML packages were not installed together | Only package metadata was checked for PyTorch, MONAI, TorchXRayVision, Docling and PaddleOCR |
| No GPU in the development environment | GPU configuration can be validated but not run |

## Security, licensing and intellectual property risks

- **PyMuPDF is AGPL-3.0 or commercial.** Using it in a network service can require publishing the service's source. Not installed.
- **No licence file** in a public repository: others have no granted rights, and contribution terms are undefined. Owner decision.
- **Public repository**: any committed secret or patient data is immediately exposed. Secret scanning and `.gitignore` rules for medical formats and weights were added.
- Model weights and medical datasets each carry their own terms, often stricter than the code's licence. Every manifest starts as unverified.
- The product name has not been checked for trademark conflicts.

## Proposed foundation changes

Carried out in Phase 0: contracts, registries, documentation, a runnable frontend and backend shell, Docker Compose, CI and handoffs. Results: [FOUNDATION_COMPLETION_REPORT.md](../handoff/FOUNDATION_COMPLETION_REPORT.md).
