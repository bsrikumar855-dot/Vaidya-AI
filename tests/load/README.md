# Load Tests

**Status: NOT_STARTED; no performance number has been measured.** Owner: Codex. The tool is not chosen yet.

Targets: NFR-01 (reads p95 ≤ 500 ms) and NFR-02 (job submission p95 ≤ 1 s).

Proposed reference load: 50 concurrent users, 20 reads/s, 1 submission/s for 10 minutes, with 1,000 cases in one workspace and 50 workspaces in total. Record hardware, commit and dataset with every result. Use the stub-free API path but keep external providers disabled. Run only against an environment you own.
