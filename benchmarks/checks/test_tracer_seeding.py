import numpy as np

from benchmarks.competitors.tracer.seeding import reorder
from benchmarks.round2_pipeline import tasks


def test_seeded_public_input_permutation_preserves_trace_feature_alignment():
    logged = [(f"input{i}", str(i % 3)) for i in range(40)]
    vectors = np.arange(40).reshape(-1, 1)
    seen = []
    for seed in (0, 1, 2):
        records, features = reorder(logged, vectors, seed, True)
        assert all(text == f"input{int(vector[0])}" for (text, _), vector in zip(records, features))
        assert set(records) == set(logged)
        seen.append(tuple(features.ravel()))
    assert len(set(seen)) == 3
    assert np.array_equal(vectors, np.arange(40).reshape(-1, 1))
    assert reorder(logged, vectors, 0, False)[0] is logged


def test_current_main_comparison_is_isolated_and_prioritizes_stepdown(tmp_path, monkeypatch):
    monkeypatch.setenv("STEPDOWN_RESULTS_NAME", "r2-main-test")
    monkeypatch.setenv("STEPDOWN_RUN_PREFIX", "r2-main-test")
    monkeypatch.setenv("STEPDOWN_SEEDED_COMPARISON", "1")
    jobs = tasks("b", [], "encoder", "cache", tmp_path, tmp_path, "tracer-python")
    assert [j["name"] for j in jobs[:2]] == ["banking77-stepdown", "clinc150-stepdown"]
    for job in jobs:
        assert "/r2-main-test/" in job["output"]
        if "tracer" in job["name"]:
            assert "--input-order-seeded" in job["command"]
            assert "0.99,0.97" in job["command"]
        else:
            assert job["command"][job["command"].index("--methods") + 1] == "stepdown"
