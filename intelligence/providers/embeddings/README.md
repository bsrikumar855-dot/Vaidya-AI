# Embedding providers

- `FastEmbedEmbedder` and `FastEmbedReranker`: local ONNX models, downloaded on first use. A failed
  download raises `ModelLoadError`; nothing is substituted. No model manifest exists for them yet.
- `GeminiEmbedder`: external API (`external=True`), used only when the request allows external
  providers. Tested against a mocked response; a live call from the build session returned HTTP 401.
- The vector index is in [providers/storage](../storage/README.md).

Relevance floors are defaults that have not been calibrated.
