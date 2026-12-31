# Source registry

[sources.yaml](sources.yaml) decides which sources exist, what may be stored and who still has to approve something. A connector refuses to run unless its entry has `enabled: true`, `verification.status: VERIFIED` and no `blocked_by`, and it contacts only the entry's `api_host`.

To enable a source:

1. Read the current terms on the publisher's site and set `verification.status` to `VERIFIED` with the date and reference.
2. Resolve `blocked_by`, if present.
3. Implement and test the connector with recorded, non-copyright fixtures.
4. Set `enabled: true` in a reviewed pull request.

No entry is `VERIFIED` yet: publisher sites were unreachable from the setup environment, so terms come from search summaries or prior knowledge, as each entry states.
