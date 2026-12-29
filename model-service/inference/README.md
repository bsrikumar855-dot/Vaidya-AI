# Inference runners

Implemented in `../app/inference.py` (ONNX only). One runner spec per model: load a checkpoint only after its SHA-256 matches the manifest (SEC-11), run it, and return output that validates against the manifest's `output_schema` or fail with `MODEL_OUTPUT_INVALID` (SAFE-11). Owner: Claude Code. Status: PARTIAL; no medical checkpoint has been run.
