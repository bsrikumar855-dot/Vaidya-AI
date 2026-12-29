# Literature providers

PubMed (E-utilities) and Europe PMC connectors with rate limiting, timeouts, a size cap and text
sanitizing. A connector refuses to run while its entry in
[sources.yaml](../../../knowledge/source-registry/sources.yaml) has `enabled: false`, which is the
current state of every source. Tested against synthetic responses only; no live call has been run.
