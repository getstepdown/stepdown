"""Exact-match candidates learned from consistent teacher outputs."""

from collections import Counter
from collections.abc import Iterable

from ..split import group_records
from ..store import Record


def learn_exact(records: Iterable[Record], min_repeats: int = 1) -> dict[str, str]:
    """Learn consistent normalized lookups, e.g. `learn_exact(train, min_repeats=2)`."""
    if min_repeats < 1:
        raise ValueError("min_repeats must be positive.")
    exact: dict[str, str] = {}
    for key, rows in sorted(group_records(records).items()):
        counts = Counter(row.output for row in rows)
        if key and len(rows) >= min_repeats and len(counts) == 1:
            exact[key] = rows[0].output
    return exact
