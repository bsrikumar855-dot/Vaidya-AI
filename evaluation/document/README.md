# Document Evaluation

**Status: PARTIAL.** `run.py` measures E02, E03, E04 and the OCR character error rate on synthetic documents; table cell F1, code accuracy and unreadable-region recall are not measured. Covers E01–E05. Input: synthetic reports with exact ground truth (DS-01), in digital, clean-scan and degraded-scan versions. Output: character error rate, table cell F1, entity and assertion F1, code accuracy, unreadable-region recall. A wrong number reported as readable is counted separately from a missed one: it is the more dangerous error.
