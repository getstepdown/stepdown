"""The comparison must match seeds and retain undefined no-acceptance error."""

import csv
import json

from benchmarks.compare_accepted_error import update


def test_only_matching_two_thread_seeds_enter_comparison(tmp_path):
    base = dict(
        dataset="banking77",
        scenario="iid",
        size=1000,
        epsilon=0.03,
        input_order_seeded=True,
        machine="mac",
        cpu="cpu",
        gpu="gpu",
        onnxruntime_provider="CPUExecutionProvider",
    )
    reference = [
        dict(base, seed=0, method="stepdown", n_cheap=10, coverage=0.1, cheap_disagreement=0),
        dict(
            base,
            seed=1,
            method="stepdown",
            n_cheap=0,
            coverage=0,
            cheap_disagreement="",
            onnxruntime_provider="not-used",
        ),
        dict(base, seed=2, method="stepdown", n_cheap=90, coverage=0.9, cheap_disagreement=0.1),
    ]
    folder = tmp_path / "results/dev/r2-overnight/a/banking77-scale"
    folder.mkdir(parents=True)
    for stage in ("a", "c"):
        path = tmp_path / f"results/dev/r2-overnight/{stage}/banking77-scale/summary.csv"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as h:
            writer = csv.DictWriter(h, fieldnames=reference[0].keys())
            writer.writeheader()
            writer.writerows(reference if stage == "a" else [dict(reference[0], n_cheap=999)])
    checkpoint = tmp_path / "data/r2/tracer-checkpoints/profile/rows.json"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_text(
        json.dumps(
            dict(
                rows=[
                    dict(
                        base,
                        method="tracer-no-gbt",
                        seed=0,
                        n_cheap=100,
                        coverage=1,
                        cheap_disagreement=0.02,
                    ),
                    dict(
                        base,
                        method="tracer-no-gbt",
                        seed=1,
                        n_cheap=100,
                        coverage=1,
                        cheap_disagreement=0.04,
                    ),
                ]
            )
        )
    )
    result = update(tmp_path)[0]
    assert result["tracer_exceedances"] == 1
    assert result["tracer_accepted_errors"] == 6
    assert result["stepdown_accepted_count"] == 10
    assert result["stepdown_accepted_errors"] == 0
    assert result["seeds"] == 2


def test_legacy_iid_repetitions_count_as_one_effective_split(tmp_path):
    checkpoint = tmp_path / "data/r2/tracer-checkpoints/legacy/rows.json"
    checkpoint.parent.mkdir(parents=True)
    base = dict(
        dataset="banking77",
        scenario="iid",
        size=1000,
        epsilon=0.03,
        method="tracer-no-gbt",
        n_cheap=100,
        n_test=200,
        coverage=0.5,
        cheap_disagreement=0.02,
        machine="mac",
        cpu="cpu",
        gpu="gpu",
        onnxruntime_provider="CPUExecutionProvider",
    )
    checkpoint.write_text(json.dumps(dict(rows=[dict(base, seed=i) for i in (0, 1, 2)])))
    result = update(tmp_path)[0]
    assert result["seeds"] == 3
    assert result["effective_fit_splits"] == 1
    assert result["tracer_accepted_count"] == 100
    assert result["tracer_accepted_errors"] == 2
    assert "1 effective split" in (tmp_path / "results/r2-vs-tracer/accepted-error.md").read_text()
