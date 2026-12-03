"""Regression checks for review items in PRs #1, #3 and #5."""

from benchmarks import run
from benchmarks.check_doc_numbers import check
from benchmarks.datasets import normalize
from stepdown.normalize import normalize as core_normalize


def test_leakage_uses_library_unicode_normalization():
    assert normalize is core_normalize
    assert normalize("  Ｓtraße—REFUND! ") == "strasse refund"


def test_shift_guard_checks_stepdown_and_fails_below_95_percent():
    row = dict(method="stepdown", scenario="unseen-class", size=10000, seed=1, epsilon=0.01)
    assert not run.stress_failures([dict(row, coverage=0.05)])
    assert run.stress_failures([dict(row, coverage=0.0501)])
    assert run.stress_failures([dict(row, scenario="clinc-oos", coverage=0.08)])
    assert not run.stress_failures([dict(row, method="small-model", coverage=1)])


def test_doc_result_links_exist():
    assert check() == []
