# Dependency Map

Internal dependencies between modules. Third-party packages are in [TECH_STACK.md](TECH_STACK.md).

## Packages

```mermaid
flowchart BT
  C["vaidya_contracts"]
  I[intelligence] --> C
  B["app (backend)"] --> C
  B --> I
  M[model_service] --> C
  T["shared-contracts (TypeScript)"]
  F[frontend] --> T
  I -. HTTP .-> M
  F -. HTTP .-> B
```

Forbidden: `intelligence` → `app`; `model_service` → `intelligence` or `app`; anything → `frontend`; contracts → anything internal.

## Build order

| Order | Needs first | Unlocks |
| --- | --- | --- |
| 1 | Contracts v1 (done) | Everything |
| 2 | Platform: authentication, workspaces, cases, storage, jobs | Any end-to-end feature |
| 2 | Intelligence: E01, E02, E22, E24 and the orchestration skeleton | Every other engine |
| 3 | E03, E04, E05 | Documents (M04), timeline (M09) |
| 3 | E08, E09, E10, E12 | Research (M07), claims (M06) |
| 3 | A licensed CXR model, then E06, E21 | Imaging (M05) |
| 4 | E15, E19, E18, E20 | Verified claims |
| 5 | E16, E17, E11 | Multimodal (M08), timeline, graph (M10) |
| 6 | Reviews and reports with A08 | M12 |

Rows with the same number can proceed in parallel. The platform can build against `UNAVAILABLE` results and labelled `FIXTURE` data until an engine is ready.

## Critical external dependencies

| Dependency | Blocks | State |
| --- | --- | --- |
| Verified CXR model licence, weights and checksum | FR-0502, FR-0503 | Pending |
| PDF library licence decision (PyMuPDF is AGPL-3.0 or commercial) | FR-0401 | Owner decision |
| LLM provider credentials and data policy | FR-0601 onward, unless a local model is chosen | Not configured |
| Labelled evaluation data | NFR-06 for every engine | Not acquired |
| GPU | Practical CT, MRI and segmentation work (V2) | Not available |

Tracked in [BLOCKERS.md](../development/BLOCKERS.md).
