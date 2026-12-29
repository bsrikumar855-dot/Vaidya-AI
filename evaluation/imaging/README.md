# Imaging Evaluation

**Status: BLOCKED** on model licence, checkpoint and dataset approval. Covers E06 and E21. Protocol: [MODEL_BENCHMARKING.md](../../docs/evaluation/MODEL_BENCHMARKING.md). The out-of-distribution rejection suite can be built first because it needs no clinical labels. Rejection behaviour of the E06 gate is unit-tested on a few synthetic inputs (`intelligence/tests/test_advanced_engines.py`); no false-accept rate has been measured, and the gate cannot tell from pixels whether a grayscale image is a chest.
