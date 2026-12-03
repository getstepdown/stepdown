"""Offline teacher agreement diagnostics."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from math import comb

from sklearn.feature_extraction.text import TfidfVectorizer

from .store import Record

NEAR_COSINE = 0.90
MIN_REPEAT_SHARE = 0.10


def _votes(rows: Sequence[Record], *, normalized: bool = True) -> dict[str, Counter[str]]:
    groups: dict[str, Counter[str]] = {}
    for row in rows:
        key = row.normalized_input if normalized else row.input
        groups.setdefault(key, Counter())[row.output] += 1
    return groups


def _near_pairs(keys: Sequence[str]) -> Iterator[tuple[str, str]]:
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), token_pattern=r"(?u)\b\w+\b")
    if not any(any(char.isalnum() or char == "_" for char in key) for key in keys):
        return
    reference = vectorizer.fit_transform(keys)
    for start in range(0, len(keys), 64):
        scores = (reference[start : start + 64] @ reference.T).tocsr()
        for offset in range(scores.shape[0]):
            index = start + offset
            lo, hi = scores.indptr[offset : offset + 2]
            for neighbor in scores.indices[lo:hi][scores.data[lo:hi] >= NEAR_COSINE]:
                if neighbor > index:
                    yield keys[index], keys[neighbor]


def _pair_summary(pairs: int, disagreements: int) -> dict[str, int | float | None]:
    return {
        "pairs": pairs,
        "disagreements": disagreements,
        "rate": disagreements / pairs if pairs else None,
    }


def teacher_consistency(rows: Sequence[Record], budgets: Sequence[float]) -> dict[str, object]:
    """Summarize observed response pairs and an optimistic exact-input coverage ceiling."""
    groups = _votes(rows)
    exact = exact_wrong = near = near_wrong = 0
    exposed = set()
    strata = []
    repeat_rows = 0
    for key, counts in groups.items():
        count = counts.total()
        minority = count - max(counts.values())
        if count > 1:
            repeat_rows += count
        strata.append((minority / count, count))
        exact += comb(count, 2)
        exact_wrong += comb(count, 2) - sum(comb(n, 2) for n in counts.values())
        if minority:
            exposed.add(key)
    for key, other in _near_pairs(list(groups)):
        left, right = groups[key], groups[other]
        pairs = left.total() * right.total()
        wrong = pairs - sum(count * right[label] for label, count in left.items())
        near += pairs
        near_wrong += wrong
        if wrong:
            exposed.update((key, other))
    repeat_share = repeat_rows / len(rows) if rows else 0.0
    strata.sort()
    ceilings: list[dict[str, float | None]] = []
    for budget in budgets:
        if repeat_share < MIN_REPEAT_SHARE:
            ceilings.append({"target_error": budget, "optimistic_coverage": None})
            continue
        accepted = 0.0
        slack = 0.0
        for rate, count in strata:
            excess = rate - budget
            if excess > 0 and excess * count > slack:
                accepted += slack / excess
                break
            accepted += count
            slack -= excess * count
        ceilings.append(
            {
                "target_error": budget,
                "optimistic_coverage": min(1.0, accepted / len(rows)) if rows else None,
            }
        )
    literal = _votes(rows, normalized=False)
    literal_pairs = sum(comb(counts.total(), 2) for counts in literal.values())
    literal_wrong = literal_pairs - sum(
        comb(count, 2) for counts in literal.values() for count in counts.values()
    )
    return {
        "exact_literal": _pair_summary(literal_pairs, literal_wrong),
        "exact_normalized": _pair_summary(exact, exact_wrong),
        "near_distinct": _pair_summary(near, near_wrong),
        "near_cosine_min": NEAR_COSINE,
        "repeat_rows": repeat_rows,
        "total_rows": len(rows),
        "minimum_repeat_share_for_ceiling": MIN_REPEAT_SHARE,
        "rows_in_conflicting_inputs": sum(groups[key].total() for key in exposed),
        "exact_only_empirical_coverage_ceiling": ceilings,
    }
