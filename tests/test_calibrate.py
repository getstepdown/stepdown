"""Error-bound properties, fixed sequence behavior, and a 200-seed simulation."""

from bisect import bisect_right

import numpy as np
import pytest
from hypothesis import given
from hypothesis import strategies as st
from scipy.stats import binom

from stepdown.calibrate import (
    Trial,
    candidate_sequence,
    clopper_pearson_lower,
    clopper_pearson_upper,
    fixed_sequence,
    minimum_zero_error_count,
    semantic_candidates,
)
from stepdown.gate import ScoredPrediction, Thresholds


@given(
    n=st.integers(min_value=1, max_value=5000),
    error_draw=st.integers(min_value=0, max_value=5000),
    delta=st.floats(min_value=0.001, max_value=0.3),
)
def test_ucb_inverts_binomial_test(n, error_draw, delta):
    errors = error_draw % n
    upper = clopper_pearson_upper(errors, n, delta)
    assert errors / n <= upper <= 1
    assert binom.cdf(errors, n, upper) == pytest.approx(delta, abs=1e-10)
    assert clopper_pearson_lower(n - errors, n, delta) == pytest.approx(1 - upper)
    assert clopper_pearson_upper(errors + 1, n, delta) >= upper
    assert clopper_pearson_upper(errors, n + 1, delta) <= upper


@given(
    epsilon=st.floats(min_value=0.0005, max_value=0.3),
    delta=st.floats(min_value=0.001, max_value=0.3),
)
def test_minimum_zero_error_count_is_minimal(epsilon, delta):
    count = minimum_zero_error_count(epsilon, delta)
    assert clopper_pearson_upper(0, count, delta) <= epsilon
    assert clopper_pearson_upper(0, count - 1, delta) > epsilon


def test_edge_bounds_and_invalid_inputs():
    assert clopper_pearson_upper(0, 0, 0.05) == 1
    assert clopper_pearson_lower(0, 0, 0.05) == 0
    with pytest.raises(ValueError):
        clopper_pearson_lower(3, 2, 0.05)
    assert clopper_pearson_upper(10, 10, 0.05) == 1
    with pytest.raises(ValueError):
        clopper_pearson_upper(3, 2, 0.05)
    with pytest.raises(ValueError):
        minimum_zero_error_count(0, 0.05)


def _prediction(confidence):
    return ScoredPrediction("yes", confidence, True, 1, True)


def test_sequence_stops_before_later_easy_rows():
    order = [Thresholds(number, 0) for number in (0.9, 0.7, 0.3)]
    calibration = (
        [(_prediction(0.95), "yes")] * 90
        + [(_prediction(0.8), "no")] * 60
        + [(_prediction(0.4), "yes")] * 1500
        + [(None, "no")]
    )
    result = fixed_sequence(order, calibration, 0.1, 0.05)
    assert result.thresholds == order[0]
    assert result.passing.accepted == 90
    assert result.failed.errors == 60
    assert fixed_sequence(order[2:], calibration, 0.1, 0.05).thresholds == order[2]
    first_failure = fixed_sequence(order, [(_prediction(0.9), "no")] * 500, 0.1, 0.05)
    assert first_failure.thresholds is None and first_failure.failed.accepted == 500
    assert fixed_sequence([], calibration, 0.1, 0.05).failed is None
    assert Trial.from_answers([(None, "a")], 0.05).accepted == 0


def test_start_uses_train_scores_and_sample_size():
    train = [(_prediction(0.75), "yes")] * 80 + [(None, "yes")] * 20
    sequence = candidate_sequence(train, 500, 0.05, 0.05)
    assert sequence[0] == Thresholds(0.75, 0.05)
    assert not candidate_sequence(train, 20, 0.05, 0.05)
    assert not candidate_sequence([(None, "yes")], 500, 0.05, 0.05)


def test_max_power_prefers_the_stronger_training_candidate():
    train = [(_prediction(0.99), "yes")] * 120 + [(_prediction(0.75), "yes")] * 380
    default = candidate_sequence(train, 500, 0.05, 0.05, semantic=True)
    max_power = candidate_sequence(train, 500, 0.05, 0.05, semantic=True, max_power_start=True)
    assert default[0].confidence > max_power[0].confidence == 0.75
    assert set(max_power).issubset(default)


def test_planner_skips_candidates_below_the_projected_zero_error_floor():
    high = Thresholds(0.99, 0.35)
    broad = Thresholds(0.80, 0.35)
    train = [(_prediction(0.99), "yes")] * 298 + [(_prediction(0.80), "yes")] * 402
    kwargs = {"semantic": True, "max_power_start": True, "learned_candidates": (high, broad)}
    assert candidate_sequence(train, 700, 0.01, 0.05, **kwargs) == (broad,)
    assert candidate_sequence(train[:298], 298, 0.01, 0.05, **kwargs) == ()


def test_start_trades_projected_coverage_for_power(monkeypatch):
    high = Thresholds(0.99, 0.35)
    broad = Thresholds(0.80, 0.35)
    train = [(_prediction(0.99), "yes")] * 400 + [(_prediction(0.80), "yes")] * 400
    monkeypatch.setattr(
        "stepdown.calibrate.projected_power",
        lambda accepted, *_: 0.90 if accepted == 400 else 0.80,
    )
    kwargs = {"semantic": True, "max_power_start": True, "learned_candidates": (high, broad)}
    assert candidate_sequence(train, 800, 0.01, 0.05, **kwargs)[0] == high
    assert (
        candidate_sequence(train, 800, 0.01, 0.05, prefer_expected_coverage=True, **kwargs)[0]
        == broad
    )


def test_training_class_holdouts_keep_high_confidence_credit_on_broader_routes():
    ordinary = ScoredPrediction("yes", 0.85, True, 0.46, True)
    easy = ScoredPrediction("yes", 0.98, True, 0.10, True)
    high = ScoredPrediction("yes", 0.99, True, 0.41, True)
    folds = [[ordinary] * 6 + [easy] * 94, [high] * 6 + [easy] * 94]
    choices = {item.confidence: item for item in semantic_candidates(folds)}
    assert choices[0.99].novelty_p > 0.41
    assert choices[0.985].novelty_p == choices[0].novelty_p
    assert choices[0].credit_novelty_p == choices[0.99].novelty_p
    assert choices[0].credit_confidence == 0.99
    assert ordinary.rejection(choices[0]) == "novel_input"
    credited = ScoredPrediction("yes", 0.99, True, 0.42, True)
    assert credited.rejection(choices[0.99]) is None
    assert credited.rejection(choices[0]) is None

    for score in (ordinary, high, credited, ScoredPrediction("yes", 0.80, True, 0.50, True)):
        accepts = [score.rejection(t) is None for t in choices.values()]
        assert accepts == sorted(accepts)


def test_sparse_novelty_and_training_candidate_order():
    ordinary = ScoredPrediction("yes", 0.85, True, 0.41, True)
    easy = ScoredPrediction("yes", 0.98, True, 0.10, True)
    sparse = {item.confidence: item.novelty_p for item in semantic_candidates([])}
    assert sparse[0.925] == 0.35
    assert sparse[0.9] == sparse[0.0] == 0.40
    train = [(ordinary, "yes")] * 150 + [(easy, "yes")] * 350
    learned = (Thresholds(0.85, 0.35), Thresholds(0.9, 0.05))
    planned = candidate_sequence(
        train,
        1000,
        0.05,
        0.05,
        semantic=True,
        learned_candidates=learned,
    )
    assert planned == learned


def test_looser_budget_extends_the_tighter_training_sequence():
    high = Thresholds(0.99, 0.35)
    broad = Thresholds(0.75, 0.35)
    train = (
        [(_prediction(0.99), "yes")] * 320
        + [(_prediction(0.75), "yes")] * 673
        + [(_prediction(0.75), "no")] * 7
    )
    kwargs = {
        "semantic": True,
        "max_power_start": True,
        "learned_candidates": (high, broad),
    }
    tight = candidate_sequence(train, 1000, 0.01, 0.05, **kwargs)
    loose = candidate_sequence(train, 1000, 0.03, 0.05, anchor_epsilon=0.01, **kwargs)
    assert tight == (high,)
    assert loose == (high, broad)
    assert candidate_sequence(train, 1000, 0.03, 0.05, **kwargs) == (broad,)


def test_both_budgets_share_the_transition_to_two_band_policies():
    high = Thresholds(0.995, 0.35)
    intermediate = Thresholds(0.99, 0.35)
    broad = Thresholds(0.75, 0.4, credit_novelty_p=0.35)
    train = (
        [(_prediction(0.999), "yes")] * 500
        + [(_prediction(0.99), "yes")] * 198
        + [(_prediction(0.99), "no")] * 2
        + [(_prediction(0.75), "yes")] * 298
        + [(_prediction(0.75), "no")] * 2
    )
    for epsilon in (0.01, 0.03):
        assert candidate_sequence(
            train,
            1000,
            epsilon,
            0.05,
            semantic=True,
            max_power_start=True,
            learned_candidates=(high, intermediate, broad),
            anchor_epsilon=0.01,
        ) == (high, broad)


@pytest.mark.parametrize("planned", [False, True])
def test_false_certification_on_200_known_risk_simulations(planned):
    epsilon, delta = 0.05, 0.05
    confidence = (0.99, 0.93, 0.85, 0.65)
    # True conditional risks for the ordered cumulative subsets are
    # 2%, 4.4%, 5.02%, and 6.015%. The near-null subset makes this a
    # meaningful check of the false-certification rate.
    bin_risks = np.array([0.02, 0.068, 0.0626, 0.09])
    true_risks = np.cumsum(bin_risks) / np.arange(1, 5)
    order = tuple(Thresholds(value, 0.1) for value in confidence)
    predictions = [_prediction(value) for value in confidence]
    violations = selected_count = 0
    for seed in range(200):
        rng = np.random.default_rng(seed)
        bins = rng.integers(0, 4, 1800)
        wrong = rng.random(len(bins)) < bin_risks[bins]
        calibration = [
            (predictions[group], "no" if error else "yes")
            for group, error in zip(bins, wrong, strict=True)
        ]
        candidates = order
        if planned:
            train_bins = rng.integers(0, 4, 1800)
            train_wrong = rng.random(len(train_bins)) < bin_risks[train_bins]
            train = [
                (predictions[group], "no" if error else "yes")
                for group, error in zip(train_bins, train_wrong, strict=True)
            ]
            candidates = candidate_sequence(
                train,
                len(calibration),
                epsilon,
                delta,
                semantic=True,
                max_power_start=True,
            )
        result = fixed_sequence(candidates, calibration, epsilon, delta)
        if result.thresholds is not None:
            selected_count += 1
            rank = bisect_right([-value for value in confidence], -result.thresholds.confidence) - 1
            violations += true_risks[rank] > epsilon
    assert selected_count >= 180
    assert violations / 200 <= delta + 0.025


def test_start_skips_overconfident_configuration_with_projected_errors():
    train = (
        [(_prediction(0.99), "yes")] * 180
        + [(_prediction(0.99), "no")] * 20
        + [(_prediction(0.75), "yes")] * 800
    )
    assert candidate_sequence(train, 1000, 0.05, 0.05)[0] == Thresholds(0.75, 0.05)
