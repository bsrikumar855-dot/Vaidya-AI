# Authorization Matrix

Specifies SEC-02 and SEC-03. Workspace membership, audit queries and case permissions are enforced by the current APIs. Later resources follow the same matrix when implemented.

Roles are per workspace. A user may hold several; permissions are the union. ✓ allowed, – denied. "Own" means created by that user.

| Permission | owner | admin | clinician_reviewer | researcher | viewer |
| --- | --- | --- | --- | --- | --- |
| `workspace.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `workspace.update` | ✓ | ✓ | – | – | – |
| `workspace.delete` | ✓ | – | – | – | – |
| `member.read` | ✓ | ✓ | ✓ | ✓ | – |
| `member.manage` | ✓ | ✓ (not owners) | – | – | – |
| `policy.manage` (providers, retention, budgets) | ✓ | ✓ | – | – | – |
| `case.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `case.create`, `case.update` | ✓ | ✓ | ✓ | ✓ | – |
| `case.archive` | ✓ | ✓ | – | own | – |
| `case.access.manage` | ✓ | ✓ | – | own | – |
| `artifact.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `artifact.upload` | ✓ | ✓ | ✓ | ✓ | – |
| `artifact.delete` | ✓ | ✓ | – | own, before analysis | – |
| `case.erase` | ✓ | ✓ | – | – | – |
| `case.hold.read` | ✓ | ✓ | – | – | – |
| `case.hold.change` | ✓ | – | – | – | – |
| `analysis.submit` | ✓ | ✓ | ✓ | ✓ | – |
| `job.read`, `result.read`, `graph.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `job.cancel` | ✓ | ✓ | own | own | – |
| `trace.read` | ✓ | ✓ | ✓ | ✓ | – |
| `review.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| **`review.decide`** (approve, reject, correct) | **–** | **–** | **✓** | **–** | **–** |
| `report.generate` | ✓ | ✓ | ✓ | ✓ | – |
| `report.read`, `report.export` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `registry.read` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `audit.read` | ✓ | ✓ | – | – | – |

## Rules the table cannot show

1. **Approval is never implicit.** An owner or admin who must review needs the `clinician_reviewer` role assigned explicitly; the assignment is audited.
2. The role is a workspace permission. It does not attest that a person is a licensed clinician; the product must not say so.
3. The submitter of an analysis may review it only if workspace policy allows self-review; the default is to refuse with `FORBIDDEN`.
4. Restricted cases add an access list. The caller needs both the role permission and an entry. Owner and admin access without an entry is audited as an override. Researchers can manage access to their own visible cases and must keep their own entry when restricting a case.
5. The last active owner cannot be removed or demoted. Only owners can grant or modify ownership, including pending invitations with the owner role.
6. Services and agents act with the initiating user's workspace scope and can never hold `review.decide`, `member.manage` or `policy.manage`.
7. Platform administration (`/admin`) is a separate claim that grants registry and health management, not access to workspace content.

## Decision order

```mermaid
flowchart TD
  A[Valid session?] -- no --> U[401 UNAUTHENTICATED]
  A -- yes --> B[Member of workspace?]
  B -- no --> N[404 NOT_FOUND, audited]
  B -- yes --> C[Role has permission?]
  C -- no --> F[403 FORBIDDEN, audited]
  C -- yes --> D[Case restricted and caller not listed?]
  D -- yes --> N
  D -- no --> E[Resource rule passes?]
  E -- no --> F
  E -- yes --> OK[Execute with row-level security set]
```

Required tests: every permission × role pair, every route with no session, every id-bearing route with a foreign workspace id.
