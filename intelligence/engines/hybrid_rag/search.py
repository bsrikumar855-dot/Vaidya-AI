"""BM25 (stdlib), query expansion and reciprocal rank fusion."""

import math
import re
from collections import Counter
from collections.abc import Sequence
from typing import Any

RRF_K = 60
CANDIDATES = 50
MIN_COVERAGE = 0.34  # share of query terms a passage must contain; not calibrated
EXPANSION_ORIGIN = "builtin-abbreviations-v1"
ABBREVIATIONS = {
    "af": "atrial fibrillation",
    "bp": "blood pressure",
    "ckd": "chronic kidney disease",
    "copd": "chronic obstructive pulmonary disease",
    "hba1c": "glycated hemoglobin",
    "htn": "hypertension",
    "mi": "myocardial infarction",
    "t2dm": "type 2 diabetes mellitus",
}
_STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "do",
        "does",
        "for",
        "from",
        "how",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "should",
        "that",
        "the",
        "their",
        "there",
        "this",
        "to",
        "was",
        "were",
        "what",
        "when",
        "which",
        "who",
        "why",
        "will",
        "with",
    ]
)


def tokens(text: str) -> list[str]:
    words = re.findall(r"\d+(?:\.\d+)?|[^\W_]+", text.lower())
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
        for w in words
        if w not in _STOP
    ]


def expand(query: str) -> list[dict[str, str]]:
    found = dict.fromkeys(re.findall(r"[^\W_]+", query.lower()))
    return [
        {"term": w, "expansion": ABBREVIATIONS[w], "origin": EXPANSION_ORIGIN}
        for w in found
        if w in ABBREVIATIONS
    ]


def sparse(query: str, passages: Sequence[str], k1: float = 1.5, b: float = 0.75) -> list[Any]:
    """[(index, coverage)] for passages meeting the coverage floor, best BM25 first."""
    groups: dict[str, set[str]] = {t: {t} for t in tokens(query)}
    for item in expand(query):
        for key in tokens(item["term"]):
            groups.setdefault(key, {key}).update(tokens(item["expansion"]))
    if not groups or not passages:
        return []
    docs = [Counter(tokens(p)) for p in passages]
    lengths = [sum(d.values()) for d in docs]
    average = sum(lengths) / len(docs) or 1.0
    terms = set().union(*groups.values())
    df = {t: sum(t in d for d in docs) for t in terms}
    scored = []
    for i, doc in enumerate(docs):
        score = sum(
            math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5))
            * doc[t]
            * (k1 + 1)
            / (doc[t] + k1 * (1 - b + b * lengths[i] / average))
            for t in terms
            if doc[t]
        )
        coverage = sum(any(doc[t] for t in g) for g in groups.values()) / len(groups)
        if score > 0 and coverage >= MIN_COVERAGE:
            scored.append((score, i, coverage))
    return [(i, c) for _, i, c in sorted(scored, key=lambda s: (-s[0], s[1]))]


def fuse(*rankings: Sequence[int], k: int = RRF_K) -> list[tuple[int, float]]:
    """Reciprocal rank fusion: score = sum of 1 / (k + rank)."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, 1):
            scores[item] = scores.get(item, 0.0) + 1 / (k + rank)
    return sorted(scores.items(), key=lambda s: (-s[1], s[0]))
