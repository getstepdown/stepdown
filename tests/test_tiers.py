"""Deterministic splits, exact/rule mining, feature modes, and novelty."""

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from stepdown import Record
from stepdown.gate import NoveltyGate, ScoredPrediction, Thresholds
from stepdown.split import split_records
from stepdown.tiers.exact import learn_exact
from stepdown.tiers.model import LocalModel, ModelPrediction
from stepdown.tiers.rules import CodeTier, Rule, learn_rules, ngrams


def test_request_split_preserves_frequency_and_shuffles_class_sorted_input():
    records = [
        Record(f"Ticket {label} {index}", label)
        for label in ("billing", "shipping", "other")
        for index in range(200)
    ]
    records += [Record("ＴICKET—BILLING 0", "billing"), Record("ticket billing 0", "other")]
    train, calib = split_records(records, seed=3)
    assert (train, calib) == split_records(records, seed=3)
    assert (train, calib) != split_records(records, seed=4)
    train_keys = {row.normalized_input for row in train}
    calib_keys = {row.normalized_input for row in calib}
    assert train_keys & calib_keys == {"ticket billing 0"}
    assert len(calib) == 181
    assert len(train) + len(calib) == len(records)
    assert {id(row) for row in train}.isdisjoint(id(row) for row in calib)
    for label in ("billing", "shipping", "other"):
        assert 40 <= sum(row.output == label for row in calib) <= 80
    assert split_records([]) == ([], [])
    with pytest.raises(ValueError, match="calib_fraction"):
        split_records(records, calib_fraction=1)


def test_exact_and_rule_priority():
    rows = [
        Record("Track Package", "shipping"),
        Record("track package!", "shipping"),
        Record("outlier", "a"),
        Record("outlier!", "b"),
        Record("...", "a"),
        Record("standalone", "a"),
    ]
    exact = learn_exact(rows)
    assert exact == {"track package": "shipping", "standalone": "a"}
    assert learn_exact(rows, min_repeats=2) == {"track package": "shipping"}
    with pytest.raises(ValueError, match="min_repeats"):
        learn_exact(rows, min_repeats=0)
    assert ngrams("a b c a b") == {"a b", "a b c", "b c", "b c a", "c a", "c a b"}
    rules = (
        Rule("track package fast", "priority", 1, 12),
        Rule("track package", "shipping", 1, 30),
    )
    code = CodeTier({**exact, "track package fast": "shipping"}, rules)
    assert code.predict("track package") == ("shipping", "exact")
    assert code.predict("track package fast") == ("shipping", "exact")
    assert code.predict("track package fast today") == ("priority", "rule")
    assert code.predict("standalone") == ("a", "exact")


def test_rule_mining_ties_support_and_precision():
    rows = [Record("track the parcel", "a")] * 8 + [Record("track the package", "b")] * 8
    rules = learn_rules(rows)
    assert rules == learn_rules(rows[::-1])
    assert rules[0] == Rule("track the package", "b", 1, 8)
    assert "track the" not in {rule.phrase for rule in rules}
    assert learn_rules(rows, min_precision=0.5)[-1] == Rule("track the", "a", 0.5, 16)
    assert not learn_rules(rows, min_support=20)
    with pytest.raises(ValueError, match="min_support"):
        learn_rules(rows, min_support=0)


def test_model_vectors_coverage_and_empty_train():
    model = LocalModel.fit(
        [Record("refund invoice", "a")] * 8 + [Record("track delivery", "b")],
        seed=1,
        char_ngrams=True,
    )
    assert model is not None
    features = model.transform(["refund invoice", "track delivery"])
    assert model.vectorizer.transform(["refund invoice"]).shape == features[:1].shape
    assert len(model.labels) == 2 and model.labels == ("a", "b")
    assert np.allclose(model.predict_proba(features).sum(axis=1), 1)
    assert model.predict(features)[0].covered
    assert model.label_counts["b"] == 1
    rare = LocalModel.fit([Record("rare", "rare")], seed=1)
    assert rare is not None
    assert rare.predict(rare.transform(["rare"])) == [ModelPrediction("rare", 1.0, False)]
    assert LocalModel.fit([Record("!!!", "a")], seed=1) is None
    with pytest.raises(ValueError, match="k_min"):
        LocalModel.fit([], seed=1, k_min=0)


def test_novelty_ranks_ties_and_rejections():
    matrix = csr_matrix([[1, 0], [0, 1], [1, 0]], dtype=float)
    gate = NoveltyGate(matrix, np.array([0.5, 0.5, 0.1]), 2)
    assert np.allclose(gate.distances(matrix), [0, 0.5, 0])
    assert gate.score(ModelPrediction("a", 0.8, True), 0.5).novelty_p == 0.75
    singleton = NoveltyGate(matrix[:1], np.array([0.1]))
    assert singleton.distances(matrix[1:2])[0] == 1
    with pytest.raises(ValueError, match="positive k"):
        NoveltyGate(matrix, np.array([0.1]), 0)
    cutoff = Thresholds(0.8, 0.2)
    for signal, reason in [
        (ScoredPrediction("a", 0.8, True, 0.2, True), None),
        (ScoredPrediction("a", 0.8, False, 0.2, True), "label_underrepresented"),
        (ScoredPrediction("a", 0.8, True, 0.2, False), "no_neighbor_overlap"),
        (ScoredPrediction("a", 0.8, True, 0.1, True), "novel_input"),
        (ScoredPrediction("a", 0.7, True, 0.2, True), "low_confidence"),
    ]:
        assert signal.rejection(cutoff) == reason
