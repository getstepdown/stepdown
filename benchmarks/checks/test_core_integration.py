"""Exercise benchmark/core boundaries using public APIs and offline labels."""

import csv
import json
from pathlib import Path

import stepdown as sd
from benchmarks import run
from benchmarks.teachers import LabelTeacher


def test_core_routes_evaluates_and_reloads_without_adapter(tmp_path):
    labels = ["billing", "shipping"]
    logged = [(f"{label} request ticket {i}", label) for label in labels for i in range(600)]
    heldout = [(f"{label} request ticket fresh", label) for label in labels]
    teacher = LabelTeacher(logged + heldout)

    def fallback(text):
        return teacher.label([text], labels)[0]

    step = sd.Step("benchmark-integration", fallback, store=tmp_path / "logs.jsonl")
    step.record(logged)
    compiled = step.compile(target_error=0.1, confidence=0.95, shadow_rate=0, seed=0)
    assert compiled.report.tiers["cheap"].upper_bound <= 0.1
    assert compiled.route(heldout[0][0]).tier == "code"
    artifact = tmp_path / "artifact"
    compiled.save(artifact)
    restored = sd.load(artifact, fallback=fallback)
    assert restored(heldout[0][0]) == "billing"
    metrics = sd.evaluate(restored, heldout, cost_teacher=0.002).to_dict()
    assert metrics["coverage"] == 1
    assert metrics["cheap_path_disagreement"] == 0
    assert not (Path(run.__file__).with_name("_compat.py")).exists()


def test_smoke_uses_real_core_and_exports_calibration_diagnostics(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "ROOT", tmp_path)
    output = tmp_path / "summary"
    assert run.main(["--smoke", "--run-id", "core-integration", "--out", str(output)]) == 0
    metadata = json.loads((output / "metadata.json").read_text())
    assert metadata["implementation"] == "core"
    assert metadata["headline_eligible"] is False
    assert set(metadata["certification_units"]) <= {"request", "normalized_input"}
    if metadata["certification_units"] == ["request"]:
        assert "independent same-distribution requests" in metadata["guarantee_scope"]
    else:
        assert "equally weighted" in metadata["guarantee_scope"]
    with (output / "summary.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    assert any(
        float(r["coverage"]) > 0
        for r in rows
        if r["method"] == "stepdown" and r["scenario"] == "iid"
    )
    assert len(rows) == 45
    assert {row["implementation"] for row in rows} == {"core"}
    assert {row["teacher"] for row in rows} == {"dataset-labels-dev-only"}
    assert all(int(row["calibration_count"]) > 0 for row in rows if row["method"] == "stepdown")
    assert list((tmp_path / "results/raw/core-integration").glob("*-core-eval.json"))
    assert (output / "coverage-vs-size.png").exists()
    assert (output / "savings-vs-error.svg").exists()

    # A completed resume must not retrain; changed settings must be rejected.
    from unittest.mock import Mock

    import pytest

    monkeypatch.setattr(run.sd, "Step", Mock(side_effect=AssertionError("unexpected retrain")))
    args = ["--smoke", "--run-id", "core-integration", "--out", str(output), "--resume"]
    assert run.main(args) == 0
    with pytest.raises(ValueError, match="fingerprint"):
        run.main(args + ["--delta", "0.1"])
    monkeypatch.setattr(run, "stress_failures", lambda rows: ["injected regression"])
    assert run.main(args) == 2
