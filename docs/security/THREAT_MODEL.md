# Threat Model

Method: STRIDE per trust boundary. Status of controls: [SECURITY_POLICY.md](SECURITY_POLICY.md). Review on every new boundary, provider or artifact type, and before each release.

## Assets

1. Clinical artifacts and derived observations (de-identified, but re-identifiable in combination).
2. Integrity of findings, citations, verification and review status.
3. Credentials, sessions and provider keys.
4. Audit log.
5. Model checkpoints and knowledge indexes.

## Boundaries

```mermaid
flowchart LR
  U[Browser] -->|TB1| W[Next.js]
  W -->|TB2| A[FastAPI]
  IDP[OIDC provider] -->|TB2| A
  A -->|TB3| D[(PostgreSQL, Redis, Qdrant, object storage)]
  A -->|TB4| Q[Workers and intelligence]
  Q -->|TB3| D
  Q -->|TB5| M[Model service]
  Q -->|TB6| X[LLM providers and literature sources]
  C[Contributors and packages] -->|TB7| R[Repository and CI]
```

Uploaded files cross TB1 to TB4 and stay untrusted at every step; so does retrieved text from TB6.

## STRIDE by boundary

| Boundary | S | T | R | I | D | E |
| --- | --- | --- | --- | --- | --- | --- |
| TB1 Browser → Web | Session theft: HttpOnly cookie, rotation | XSS via document text: escape, CSP | — | Clinical data cached: `no-store` | Edge limits | Hidden UI is not a control |
| TB2 → API | Forged token: full JWT validation | Mass assignment: `additionalProperties:false` contracts | Audit in transaction | Cross-tenant ids: 404 and RLS | Body and rate limits | Role check per route |
| TB3 → Data | Per-service credentials | RLS, no public buckets | Append-only audit grant | Qdrant payload holds ids and permitted passages; filter by workspace where private | Pool and statement timeouts | Non-owner DB role |
| TB4 → Workers | Broker authentication, internal network | Validate task payloads; JSON serializer only, never pickle | Workflow and agent runs recorded | Payloads hold references only | Budgets, SAFE-10 | Workers recheck workspace scope |
| TB5 → Model service | Internal only, service token | Checksum before load, output validation | `ModelRun` for every call including refusals | No request-body logging | Size and time limits | No network egress, non-root |
| TB6 → External | TLS, fixed hosts | Text is data, not instructions | Provider and prompt version recorded | Data-class gate in E14 | Timeout, circuit breaker | Tool allowlist per agent |
| TB7 → Supply chain | Protected `main` (owner must enable) | Lockfiles, pinned actions | Pull request history | Secret scan | — | Least-privilege workflow tokens |

## Ranked risks

Likelihood and impact are judgements (1–5) for a deployed V1 without the control.

| Rank | Id | Risk | L×I | Primary control | Verified by |
| --- | --- | --- | --- | --- | --- |
| 1 | T-01 | Cross-workspace read or write through a guessed id or missing filter | 4×5 | SEC-03 | `SECT-03` |
| 2 | T-02 | Unverified or fixture output shown as a medical finding | 4×5 | SAFE-07, SAFE-12 | `SAFET-07`, `SAFET-12` |
| 3 | T-03 | Injected text in a PDF or paper steers an agent | 4×5 | SEC-12 | `SECT-12` |
| 4 | T-04 | Identifiable data uploaded and sent to an external LLM | 4×5 | SEC-07, E02 | `SECT-07` |
| 5 | T-05 | Malicious file exploits a PDF, DICOM or image parser | 3×5 | SEC-04 | `SECT-04` |
| 6 | T-06 | Fabricated citation passes as evidence | 4×4 | SAFE-05 | `SAFET-05` |
| 7 | T-07 | Tampered or pickle-based checkpoint executes code | 2×5 | SEC-11 | `SECT-11` |
| 8 | T-08 | Secret committed to a public repository | 3×4 | SEC-06, SEC-13 | CI scan |
| 9 | T-09 | Poisoned or retracted literature supports a claim | 3×4 | FR-0703 metadata, E10, E12 | RAG evaluation |
| 10 | T-10 | Runaway workflow cost | 3×3 | SAFE-10 | `SAFET-10` |
| 11 | T-11 | Clinical content leaks through logs or traces | 3×4 | NFR-05 | `SECT-LOG` |
| 12 | T-12 | Reviewer decision altered or denied later | 2×4 | SEC-09, append-only `ReviewRecord` | `SECT-09` |

## Accepted or open

- Local Compose uses plaintext and development credentials. Accepted for localhost only.
- E02 de-identification will miss some identifiers. Automated detection is never treated as proof of de-identification.
- A malicious workspace owner can read their own workspace. Out of scope.
- Provider-side retention terms have not been verified for any LLM provider.
