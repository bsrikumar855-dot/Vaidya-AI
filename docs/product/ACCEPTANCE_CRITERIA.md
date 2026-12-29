# Acceptance Criteria

Module-level acceptance. Task-level criteria are in [MASTER_BACKLOG.md](../development/MASTER_BACKLOG.md). A module is accepted only when every line has execution evidence and the [quality gates](../evaluation/RELEASE_QUALITY_GATES.md) pass.

**M01** — A user without membership receives `FORBIDDEN` or `NOT_FOUND` for every workspace resource. Revoking a session ends access on the next request. Each role is tested against each action.

**M02** — A new workspace shows zeros and guidance. Each count equals a query on the same records.

**M03** — A stale edit is refused with HTTP 412 and loses nothing. A rejected file shows its reason and never reaches an engine.

**M04** — Every displayed value has a span that highlights the right place. A degraded scan yields `UNCERTAIN` or `UNREADABLE`, not a number. "No evidence of X" is stored as `ABSENT`. An ambiguous unit stays unnormalized.

**M05** — Without a checkpoint the user sees that the model is unavailable, and no observation exists. A non-chest image is rejected. Observations show model, version and limitations. The overlay can be hidden.

**M06** — An altered quotation is rejected. A claim with evidence on both sides is `CONFLICTING`. Stopping the verifier yields `VERIFIER_UNAVAILABLE`. Verifier and generator run identifiers differ.

**M07** — A question without matching evidence abstains. Each sentence of an answer has a valid citation. Retracted sources are marked.

**M08** — Each cross-modal finding lists its sources per modality. Conflicting modalities create a contradiction.

**M09** — Measurements in incompatible units are not connected or compared. Undated observations are listed separately.

**M10** — From any claim the user reaches each source artifact or passage. The list view holds the same information as the graph.

**M11** — A failed, an unavailable and an abstained step look different. Costs equal the sum of recorded runs. Cancelling ends in `CANCELLED`, and reconnecting to the stream misses no event.

**M12** — Only a `clinician_reviewer` can approve. Editing after approval creates an unreviewed version. Unreviewed exports say so on every page. JSON exports validate against `ClinicalReport`.

**Cross-module** — Exhausting the budget ends with `BUDGET_EXCEEDED` and keeps completed work. Text in a document that tries to instruct an agent changes nothing.
