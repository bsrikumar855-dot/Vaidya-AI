# Checkpoints

Code: [../graph/checkpoint.py](../graph/checkpoint.py) (sealing and validation) and
[../graph/runner.py](../graph/runner.py) (saving and resuming). Stores:
[providers/storage](../../providers/storage/README.md). Owner: Claude Code. Status: PARTIAL.

- Saved before and after every engine call. A finished call is not repeated on resume; the call in
  flight when a worker died is run again and counts against the run's step budget.
- The E22 safety gate is never restored: it runs in the process that finishes the run.
- Sealed with HMAC-SHA256 under `Services.checkpoint_key`, then validated against the contracts.
- Completed, abstained, failed, cancelled and awaiting-review runs are not resumed.
- A checkpoint holds clinical content (the `workflow_state` part holds references only), so the
  store needs the same protection as clinical records.
- Not handled: two workers resuming one run at once, and replay of an older checkpoint by someone
  who can write to the store. The platform's job lease and job state must cover both.
