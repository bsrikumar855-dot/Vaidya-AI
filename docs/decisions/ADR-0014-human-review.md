# ADR-0014: Mandatory human review

## Status

Accepted on 2026-12-29.

## Context

Outputs are unvalidated and may mislead.

## Decision

Clinical findings end in `AWAITING_REVIEW`. Only a `clinician_reviewer` can approve; decisions are append-only `ReviewRecord`s bound to a subject version. `FIXTURE` content can never be approved.

## Alternatives

- Auto-approve above a confidence threshold: no calibrated confidence exists.
- Review reports only: findings would circulate unreviewed.

## Rationale

Accountability stays with a person (SAFE-12).

## Consequences

- Reviewers are a bottleneck.
- A correction creates a new version that needs review again.

## Review conditions

Never relaxed without clinical validation and the owner's explicit decision.
