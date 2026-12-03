"""Request-level splitting and normalized-input summaries."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from random import Random
from typing import TypeVar

from .store import Record

_Row = TypeVar("_Row")


def group_records(records: Iterable[Record]) -> dict[str, list[Record]]:
    """Group records by normalized input, e.g. `group_records(log)`."""
    groups: dict[str, list[Record]] = defaultdict(list)
    for record in records:
        groups[record.normalized_input].append(record)
    return dict(groups)


def split_records(
    records: Sequence[_Row],
    calib_fraction: float = 0.3,
    seed: int = 0,
) -> tuple[list[_Row], list[_Row]]:
    """Shuffle request positions and return independent train and calibration rows.

    Each logged request keeps its weight, including repeats of a normalized input.
    For a fixed seed, split membership depends only on the input positions.

    Example:
        `train, calibration = split_records(list(store), seed=7)`
    """
    if not 0 < calib_fraction < 1:
        raise ValueError("calib_fraction must be between zero and one.")
    shuffled = list(records)
    Random(seed).shuffle(shuffled)
    size = min(len(shuffled) - 1, max(1, round(len(shuffled) * calib_fraction))) if shuffled else 0
    return shuffled[size:], shuffled[:size]
