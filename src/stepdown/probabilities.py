"""Label probabilities logged next to a teacher answer.

Probabilities only change how the local model is trained. Certification and
shadow checks always compare against the teacher's answer itself.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import replace
from math import exp, isfinite

from .store import Record

KEY = "label_probabilities"
# Smaller targets add training rows without changing the fit noticeably.
MIN_TARGET = 0.01


class Answer(str):
    """A teacher answer that also carries the teacher's label probabilities.

    It behaves like a plain string, so existing callers keep working.

    Example:
        `Answer("billing", {"billing": 0.8, "shipping": 0.2})`
    """

    probabilities: dict[str, float]

    def __new__(cls, label: str, probabilities: Mapping[str, float]) -> Answer:
        self = super().__new__(cls, label)
        self.probabilities = _validated(probabilities)
        return self


def _validated(value: object) -> dict[str, float]:
    if not isinstance(value, Mapping):
        raise ValueError("Label probabilities must map label names to numbers.")
    result = {}
    for label, number in value.items():
        if (
            not isinstance(label, str)
            or isinstance(number, bool)
            or not isinstance(number, (int, float))
            or not isfinite(number)
            or number < 0
        ):
            raise ValueError("Label probabilities must map label names to nonnegative numbers.")
        result[label] = float(number)
    if sum(result.values()) > 1.01:
        raise ValueError("Label probabilities sum to more than one. Pass probabilities, not logs.")
    return result


def read(row: Record) -> dict[str, float] | None:
    """Return a row's validated probabilities, or None if it has none."""
    value = row.meta.get(KEY)
    if value is None:
        return None
    result = _validated(value)
    return result if sum(result.values()) > 0 else None


def strip(rows: Iterable[Record]) -> list[Record]:
    """Copy rows without probabilities, so that a compile uses answers alone."""
    return [
        replace(row, meta={key: item for key, item in row.meta.items() if key != KEY})
        if KEY in row.meta
        else row
        for row in rows
    ]


def from_top_logprobs(top: Mapping[str, float], labels: Sequence[str]) -> dict[str, float]:
    """Turn the first answer token's top log probabilities into label probabilities.

    Works when each returned token starts at most one label. Probability on other
    tokens is dropped, and the rest is rescaled to sum to one.

    Example:
        `from_top_logprobs({"bill": -0.1, "ship": -2.4}, ["billing", "shipping"])`
    """
    if not labels or len(set(labels)) != len(labels):
        raise ValueError("Provide a nonempty list of distinct labels.")
    found: Counter[str] = Counter()
    for token, value in top.items():
        text = token.strip().casefold()
        if not text:
            continue
        matches = [label for label in labels if label.casefold().startswith(text)]
        if len(matches) > 1:
            exact = [label for label in matches if label.casefold() == text]
            if len(exact) != 1:
                raise ValueError(
                    f"Token {token!r} starts several labels ({', '.join(matches[:3])}). "
                    "Use label names that differ in their first token, such as A, B, C."
                )
            matches = exact
        if matches:
            found[matches[0]] += exp(value)  # type: ignore[assignment]
    total = sum(found.values())
    return {label: number / total for label, number in found.items()} if total > 0 else {}


def training_targets(
    records: Sequence[Record],
) -> tuple[list[int], list[str], list[float]] | None:
    """Expand rows into (row index, label, weight), or None when no row has probabilities.

    Weights sum to one per row, so regularization has the same scale as before.
    Labels absent from these rows' answers are ignored. A row without usable
    probabilities counts fully toward its answer.
    """
    targets = [read(row) for row in records]
    if not any(targets):
        return None
    known = {row.output for row in records}
    index: list[int] = []
    label_out: list[str] = []
    weight: list[float] = []

    def add(position: int, target: Mapping[str, float]) -> None:
        total = sum(target.values())
        for label, number in target.items():
            index.append(position)
            label_out.append(label)
            weight.append(number / total)

    seen: set[str] = set()
    for position, (row, target) in enumerate(zip(records, targets, strict=True)):
        kept = {k: v for k, v in (target or {}).items() if k in known}
        total = sum(kept.values())
        kept = {k: v for k, v in kept.items() if v >= MIN_TARGET * total and v > 0}
        kept = kept or {row.output: 1.0}
        seen.update(kept)
        add(position, kept)
    for position, row in enumerate(records):  # keep every answered label in the classifier
        if row.output not in seen:
            add(position, {row.output: 1.0})
    return index, label_out, weight
