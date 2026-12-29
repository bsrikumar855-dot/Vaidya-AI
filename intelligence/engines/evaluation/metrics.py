"""Small, dependency-free classification metrics."""

from typing import Any


def classification_metrics(truth: list[str], predicted: list[str]) -> list[dict[str, Any]]:
    """Accuracy and macro precision, recall and F1 over the labels seen in truth or predictions."""
    pairs = list(zip(truth, predicted, strict=True))
    labels = sorted(set(truth) | set(predicted))
    precision, recall, f1 = [], [], []
    for label in labels:
        tp = sum(t == p == label for t, p in pairs)
        fp = sum(p == label != t for t, p in pairs)
        fn = sum(t == label != p for t, p in pairs)
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        precision.append(pr)
        recall.append(rc)
        f1.append(2 * pr * rc / (pr + rc) if pr + rc else 0.0)
    values = {
        "accuracy": sum(t == p for t, p in pairs) / len(pairs),
        "macro_precision": sum(precision) / len(labels),
        "macro_recall": sum(recall) / len(labels),
        "macro_f1": sum(f1) / len(labels),
    }
    return [{"name": k, "value": v, "ci_low": None, "ci_high": None} for k, v in values.items()]
