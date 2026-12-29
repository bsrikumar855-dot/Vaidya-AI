# Runbook: Incident Response

There is no production deployment, on-call rota or alerting yet. These steps cover incidents possible today.

## Secret committed

1. **Revoke or rotate the credential at its provider first.** The repository is public; assume it was copied.
2. Check the provider's usage log for misuse.
3. Remove it from the current tree and add a scan rule if the scanner missed it.
4. History rewriting needs the owner's explicit decision; it does not replace step 1.
5. Record what happened, without the value, in the [integration log](../development/INTEGRATION_LOG.md).

## Real or identifiable patient data found

1. Stop using and copying it. Tell the repository owner privately.
2. Remove access: delete the artifact, branch or volume copy; for public history the owner contacts GitHub support for purging.
3. List every place it reached: clones, CI logs, caches, external providers.
4. The owner decides on legal notification duties. Contributors must not guess.
5. Add a test or check that would have caught it.

## Unsafe output shown (unverified, fixture or fabricated content presented as a finding)

1. Disable the capability; do not hide the message.
2. Keep the correlation id, run records and versions.
3. Add the case to the [safety suite](../evaluation/SAFETY_EVALUATION.md) as a failing test before fixing.
4. Identify other affected reports and mark them for new review.

## Vulnerable dependency

Confirm the vulnerable code is reachable, upgrade through the lockfile, run the full test suite. If there is no fix, record a suppression with an expiry as described in the [security policy](../security/SECURITY_POLICY.md).
