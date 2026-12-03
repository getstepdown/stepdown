"""Unsupported task shapes must never become apparent measured wins/failures."""

from benchmarks.run import stress_failures
from benchmarks.scope_breakdown import split_records
from benchmarks.scoring import excluded_metadata, scored


def test_binary_holdouts_are_identical_and_unscored():
    for dataset, labels, label in (
        ("new_binary", ["ham", "spam"], "spam"),
        ("uci_sentiment", ["negative", "positive"], "positive"),
    ):
        metadata = excluded_metadata([(x, x) for x in labels], labels)
        assert [r["seed"] for r in metadata] == [0, 1, 2]
        assert all(r["held_out_classes"] == [label] for r in metadata)
        assert all(r["status"] == "N/A" and r["same_class_held_out_across_seeds"] for r in metadata)
        rows = [
            dict(
                dataset=dataset,
                scenario="unseen-class",
                coverage=1,
                method="stepdown",
                retained_training_classes=1,
            )
        ]
        assert scored(rows) == []
        assert stress_failures(rows) == []


def test_counts_override_names_and_cover_sparse_training_data():
    base = dict(
        dataset="sms_spam",
        scenario="unseen-class",
        coverage=1,
        method="stepdown",
        seed=0,
        size=1000,
        epsilon=0.03,
    )
    valid = dict(base, retained_training_classes=2)
    assert scored([valid]) == [valid]
    assert stress_failures([valid])
    for count in (0, 1):
        assert (
            scored([dict(base, dataset="unknown_dataset", retained_training_classes=count)]) == []
        )
    # A declared three-class catalog can still leave fewer than two observed classes.
    metadata = excluded_metadata([("only observed example", "a")], ["a", "b", "c"])
    assert len(metadata) == 3
    assert all(r["retained_training_classes"] < 2 for r in metadata)
    legacy = dict(base, dataset="unknown_dataset")
    assert scored([legacy], scenario_exclusions=metadata) == []
    # Missing counts are unknown, not inferred from a dataset's name.
    assert scored([base]) == [base]


def test_goemotions_not_scored():
    assert scored([dict(dataset="goemotions", scenario="iid", coverage=0)]) == []


def test_scope_denominators_do_not_hide_oos_errors():
    records = [
        dict(truth="intent", answer="intent", tier="model"),
        dict(truth="intent", answer="intent", tier="fallback"),
        dict(truth="oos", answer="intent", tier="rule"),
    ]
    result = split_records(records)
    assert result["in_scope"]["coverage"] == 0.5
    assert result["in_scope"]["accepted_error"] == 0
    assert result["out_of_scope"]["accepted_error"] == 1
    assert split_records([])["in_scope"]["accepted_error"] is None


def test_report_archives_binary_rows_and_preserves_subset_failures(tmp_path):
    import csv
    import json

    from benchmarks.metrics import measure
    from benchmarks.reporting import write

    metrics = measure(
        [dict(truth="ham", teacher="ham", answer="ham", tier="model", latency_ms=1)],
        0.03,
        0.05,
        0.02,
        0.002,
    )
    base = dict(metrics, dataset="new_binary", seed=0, size=1000, epsilon=0.03, method="stepdown")
    rows = [dict(base, scenario=scenario) for scenario in ("iid", "unseen-class", "subset-to-full")]
    metadata = dict(
        dataset="new_binary",
        scenario_exclusions=excluded_metadata([("h", "ham"), ("s", "spam")], ["ham", "spam"]),
        teacher="dataset-labels-dev-only",
        headline_eligible=False,
        implementation="core",
        stress_failures=[
            "unseen-class seed=0 logs=1000 epsilon=0.03: fallback=0% <95%",
            "subset-to-full seed=0",
        ],
    )
    write(rows, tmp_path, metadata)
    assert {r["scenario"] for r in csv.DictReader((tmp_path / "summary.csv").open())} == {
        "iid",
        "subset-to-full",
    }
    unscored = list(csv.DictReader((tmp_path / "unscored.csv").open()))
    assert len(unscored) == 1 and unscored[0]["scoring_status"] == "N/A"
    saved = json.loads((tmp_path / "metadata.json").read_text())
    assert saved["stress_failures"] == ["subset-to-full seed=0"]
    assert len(saved["unscored_stress_failures"]) == 1
    assert saved["unscored_stress_failures"][0].startswith("unseen-class seed=0 ")


def test_contradictory_metadata_cannot_drop_a_scored_failure(tmp_path):
    import pytest

    from benchmarks.reporting import write

    row = dict(
        dataset="toy3",
        scenario="unseen-class",
        method="stepdown",
        seed=0,
        size=60,
        epsilon=0.03,
        coverage=0.5,
        retained_training_classes=2,
    )
    failures = stress_failures([row])
    metadata = dict(
        dataset="toy3",
        stress_failures=failures,
        scenario_exclusions=excluded_metadata([("a", "a"), ("b", "b")], ["a", "b"]),
    )
    with pytest.raises(ValueError, match="metadata contradicts a scored row"):
        write([row], tmp_path / "report", metadata)
    assert metadata["stress_failures"] == failures
    assert not (tmp_path / "report" / "metadata.json").exists()
