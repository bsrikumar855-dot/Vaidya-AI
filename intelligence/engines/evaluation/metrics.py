"""Small, dependency-free metrics with intervals.

Proportions get a Wilson 95% interval. Macro averages and per-query means get a percentile
bootstrap 95% interval with a fixed seed, so a rerun gives the same numbers.
"""

import math
import random
from collections import Counter
from collections.abc import Callable, Sequence
from typing import Any, TypeVar

Z = 1.96
RESAMPLES = 1000
BOOTSTRAP_SEED = 20260101
T = TypeVar("T")


def wilson(successes: int, total: int) -> tuple[float, float]:
    p = successes / total
    centre = p + Z * Z / (2 * total)
    margin = Z * math.sqrt(p * (1 - p) / total + Z * Z / (4 * total * total))
    scale = 1 + Z * Z / total
    low, high = (centre - margin) / scale, (centre + margin) / scale
    return max(0.0, min(low, p)), min(1.0, max(high, p))


def bootstrap(
    items: Sequence[T], statistic: Callable[[Sequence[T]], Sequence[float]]
) -> list[tuple[float | None, float | None]]:
    """Percentile interval per value of `statistic`; (None, None) for fewer than two items."""
    if len(items) < 2:
        return [(None, None)] * len(statistic(items))
    rng = random.Random(BOOTSTRAP_SEED)  # noqa: S311 - reproducibility, not security  # nosec B311
    samples = [statistic(rng.choices(items, k=len(items))) for _ in range(RESAMPLES)]
    bounds = []
    for values in zip(*samples, strict=True):
        ordered = sorted(values)
        bounds.append((ordered[int(0.025 * RESAMPLES)], ordered[int(0.975 * RESAMPLES) - 1]))
    return bounds


def mean_metric(name: str, values: Sequence[float]) -> dict[str, Any]:
    mean = sum(values) / len(values)
    [(low, high)] = bootstrap(values, lambda v: (sum(v) / len(v),))
    return {"name": name, "value": mean, "ci_low": low, "ci_high": high}


def edit_distance(reference: str, hypothesis: str) -> int:
    """Levenshtein distance: insertions, deletions and substitutions."""
    previous = list(range(len(hypothesis) + 1))
    for i, a in enumerate(reference, 1):
        current = [i]
        for j, b in enumerate(hypothesis, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (a != b)))
        previous = current
    return previous[-1]


def recall_at(relevance: Sequence[int], relevant: int, k: int) -> float:
    """`relevance` holds the grade of each ranked item; `relevant` counts items with a grade."""
    return sum(g > 0 for g in relevance[:k]) / relevant


def ndcg_at(relevance: Sequence[int], ideal: Sequence[int], k: int) -> float:
    """Gain 2^grade - 1, log2 discount. `ideal` lists every grade that exists for the query."""

    def dcg(grades: Sequence[int]) -> float:
        return sum((2**g - 1) / math.log2(i + 2) for i, g in enumerate(grades[:k]))

    best = dcg(sorted(ideal, reverse=True))
    return dcg(relevance) / best if best else 0.0


def _macro(pairs: Counter[tuple[str, str]], labels: Sequence[str]) -> tuple[float, ...]:
    total = sum(pairs.values())
    precision, recall, f1 = [], [], []
    for label in labels:
        tp = pairs[label, label]
        fp = sum(n for (t, p), n in pairs.items() if p == label != t)
        fn = sum(n for (t, p), n in pairs.items() if t == label != p)
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        precision.append(pr)
        recall.append(rc)
        f1.append(2 * pr * rc / (pr + rc) if pr + rc else 0.0)
    return (
        sum(n for (t, p), n in pairs.items() if t == p) / total,
        sum(precision) / len(labels),
        sum(recall) / len(labels),
        sum(f1) / len(labels),
    )


def classification_metrics(truth: list[str], predicted: list[str]) -> list[dict[str, Any]]:
    """Accuracy and macro precision, recall and F1 over the labels seen in truth or predictions."""
    pairs = list(zip(truth, predicted, strict=True))
    labels = sorted(set(truth) | set(predicted))
    values = _macro(Counter(pairs), labels)
    bounds = bootstrap(pairs, lambda sample: _macro(Counter(sample), labels))
    if len(pairs) > 1:
        bounds[0] = wilson(sum(t == p for t, p in pairs), len(pairs))
    names = ("accuracy", "macro_precision", "macro_recall", "macro_f1")
    return [
        {"name": n, "value": v, "ci_low": low, "ci_high": high}
        for n, v, (low, high) in zip(names, values, bounds, strict=True)
    ]
