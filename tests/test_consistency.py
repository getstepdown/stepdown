"""Teacher disagreement estimates from imported labels."""

from stepdown import Record
from stepdown.consistency import teacher_consistency


def test_disagreement_counts_and_coverage_ceiling():
    rows = [Record("same", "yes"), Record("Same!", "no")]
    stats = teacher_consistency(rows, [0.1])
    assert stats["exact_literal"] == {"pairs": 0, "disagreements": 0, "rate": None}
    assert stats["exact_normalized"] == {"pairs": 1, "disagreements": 1, "rate": 1}
    assert stats["rows_in_conflicting_inputs"] == 2
    assert stats["exact_only_empirical_coverage_ceiling"] == [
        {"target_error": 0.1, "optimistic_coverage": 0}
    ]
    near = [
        Record("check my long pending card payment transfer status now", "a"),
        Record("check my long pending card payment transfer status now please", "b"),
    ]
    assert teacher_consistency(near, [])["near_distinct"] == {
        "pairs": 1,
        "disagreements": 1,
        "rate": 1,
    }


def test_sparse_repeats_suppress_ceiling_at_both_budgets():
    rows = [Record("repeat", "a"), Record("repeat", "b")]
    rows.extend(Record(f"unique {i}", "a") for i in range(19))
    stats = teacher_consistency(rows, [0.01, 0.03])
    assert stats["repeat_rows"] == 2
    assert stats["total_rows"] == 21
    assert stats["minimum_repeat_share_for_ceiling"] == 0.10
    assert stats["exact_only_empirical_coverage_ceiling"] == [
        {"target_error": 0.01, "optimistic_coverage": None},
        {"target_error": 0.03, "optimistic_coverage": None},
    ]

    boundary = teacher_consistency(rows[:-1], [0.01])
    assert boundary["exact_only_empirical_coverage_ceiling"][0]["optimistic_coverage"] is not None
