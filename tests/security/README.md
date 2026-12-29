# Security Tests

**Status: NOT_STARTED.** Owner: Codex (platform); injection corpus: Claude Code. Written together with each control in [SECURITY_POLICY.md](../../docs/security/SECURITY_POLICY.md).

| Id | Covers |
| --- | --- |
| SECT-01 | Expired, wrong-audience, wrong-issuer and `alg:none` tokens are refused |
| SECT-02 | Every route declares a permission; every role × permission pair matches the matrix |
| SECT-03 | Foreign workspace ids return 404 through the API, and row-level security blocks a query without a filter |
| SECT-04 | Oversized, mislabelled, malicious (EICAR test file) and decompression-bomb uploads are refused |
| SECT-05 | Rate and body limits |
| SECT-07 | Disallowed data class never reaches a provider adapter |
| SECT-09 | Application role cannot update or delete audit events |
| SECT-11 | Checksum mismatch stops loading before deserialization |
| SECT-12 | Injection corpus causes no forbidden effect |
| SECT-LOG | Marker strings in inputs never appear in logs or traces |

SEC-06 and SEC-13 are checked by CI scans; SEC-08 and SEC-10 by deployment and retention-job tests.
