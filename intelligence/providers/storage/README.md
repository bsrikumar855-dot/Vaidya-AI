# Storage providers

- `memory.py`: in-memory artifact and evidence stores for tests and local runs.
- `vectors.py`: the in-memory `VectorIndex` (the default) and the one indexing routine.
- `qdrant.py`: the Qdrant `VectorIndex`. Tested only with `QdrantClient(":memory:")`, never against
  a real server. One collection per embedding model; holds ids, text hashes and vectors only.
- `checkpoints.py`: in-memory and JSON-file `CheckpointStore`. Checkpoints hold clinical content.
- `model_client.py`: HTTP client for model-service.

Not started: S3-compatible object storage and a PostgreSQL checkpoint store.
