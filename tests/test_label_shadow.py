"""Live label-specific drift evidence, persistence and routing."""

import asyncio

import pytest
from conftest import rule_rows

from stepdown import compile_step, load
from stepdown.monitor import ShadowMonitor


def test_label_monitor_isolates_sibling_shift_and_spends_across_labels(tmp_path):
    monitor = ShadowMonitor(
        lambda text: "new sibling" if text == "shift" else "healthy",
        1,
        0.03,
        0.05,
        20,
        labels=("affected", "healthy"),
    )
    for _ in range(20):
        for _ in range(20):
            monitor.sample("ok", "healthy", "model")
        monitor.sample("shift", "affected", "model")
    assert monitor.label_stats("affected").disabled
    assert monitor.label_stats("affected").lower_bound > 0.03
    assert not monitor.label_stats("healthy").disabled
    assert not monitor.is_disabled("model")


def test_label_disabling_covers_batch_async_and_artifact(tmp_path):
    policy = compile_step(
        "labels", rule_rows(), fallback=lambda _: "teacher", shadow_rate=1, target_error=0.08
    )
    assert policy.monitor.labels == ("refund", "shipping")
    policy.monitor._restore(["label:refund"])
    assert policy.route("request a refund 99999").reason == "label_disabled_by_monitor"
    assert policy.route("track my package 99999").tier == "code"
    assert policy.route_batch(["request a refund 99999"])[0].tier == "fallback"
    assert asyncio.run(policy.aroute("request a refund 99999")).tier == "fallback"
    policy.save(tmp_path)
    restored = load(tmp_path, fallback=lambda _: "teacher")
    assert restored.route("request a refund 99999").tier == "fallback"


def test_label_state_resumes_partial_windows(tmp_path):
    from stepdown.store import ShadowStateStore

    store = ShadowStateStore(tmp_path / "state.db")

    def make():
        monitor = ShadowMonitor(lambda _: "sibling", 1, 0.03, 0.05, 10, labels=("old",))
        monitor._bind(store, "policy")
        return monitor

    first = make()
    for _ in range(5):
        first.sample("x", "old", "code")
    second = make()
    assert second.label_stats("old").observations == 5
    for _ in range(5):
        second.sample("x", "old", "model")
    assert first.is_disabled("label:old")


def test_exported_exact_table_respects_label_disables(tmp_path):
    import runpy

    policy = compile_step(
        "labels", rule_rows(), fallback=lambda _: "teacher", shadow_rate=1, target_error=0.08
    )
    text = next(text for text, label in policy._code.exact.items() if label == "refund")
    policy.monitor._restore(["label:refund"])
    policy.save(tmp_path)
    assert runpy.run_path(str(tmp_path / "rules.py"))["run"](text) is None


def test_label_drift_compares_against_compile_baseline():
    from stepdown.calibrate import clopper_pearson_lower

    monitor = ShadowMonitor(
        lambda text: text,
        1,
        0.01,
        0.05,
        100,
        labels=("affected", "healthy"),
        label_error_bounds={"affected": 0.10},
    )
    for index in range(100):
        for _ in range(40):
            monitor.sample("healthy", "healthy", "model")
        monitor.sample("sibling" if index < 10 else "affected", "affected", "model")
    stats = monitor.label_stats("affected")
    assert stats.lower_bound == clopper_pearson_lower(10, 100, 0.05 / 4)
    assert 0.01 < stats.lower_bound < 0.10
    assert not stats.disabled
    assert monitor.label_stats("healthy").observations == 0

    for index in range(100):
        for _ in range(40):
            monitor.sample("healthy", "healthy", "model")
        monitor.sample("sibling" if index < 30 else "affected", "affected", "model")
        if index < 99:
            assert not monitor.is_disabled("label:affected")
    assert monitor.label_stats("affected").disabled
    assert not monitor.is_disabled("model")


def test_compile_baseline_survives_loading_without_a_teacher(tmp_path):
    from stepdown.artifact import read_manifest
    from stepdown.calibrate import clopper_pearson_upper
    from stepdown.split import split_records

    rows = list(rule_rows())
    policy = compile_step("labels", rows, target_error=0.08, shadow_rate=1)
    _, calibration = split_records(rows, 0.3, 0)
    held_out = calibration[policy.report.novelty_records :]
    accepted = [policy.route(row.input).answer for row in held_out]
    assert policy.report.thresholds is None
    assert set(accepted) == {"refund", "shipping"}
    expected = {
        label: clopper_pearson_upper(0, accepted.count(label), 0.05 / 4) for label in set(accepted)
    }
    policy.save(tmp_path)
    assert read_manifest(tmp_path)["label_error_bounds"] == pytest.approx(expected)
    restored = load(tmp_path, fallback=lambda _: "teacher")
    assert restored.monitor._label_error_bounds == pytest.approx(expected)
    expected_code = {
        label: clopper_pearson_upper(0, accepted.count(label), 0.05 / 8) for label in set(accepted)
    }
    assert read_manifest(tmp_path)["tier_label_error_bounds"]["code"] == pytest.approx(
        expected_code
    )
    assert restored.monitor._tier_label_error_bounds["code"] == pytest.approx(expected_code)


def test_pre_baseline_artifact_keeps_tier_monitor_and_uses_no_label_null(tmp_path):
    import json

    policy = compile_step("legacy", rule_rows(), target_error=0.08, shadow_rate=1)
    policy.save(tmp_path)
    manifest_path = tmp_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    del manifest["label_error_bounds"]
    manifest_path.write_text(json.dumps(manifest))
    restored = load(tmp_path, fallback=lambda _: "refund")
    assert restored.route("request a refund 99999").shadowed
    assert restored.monitor.stats("code").observations == 1
    assert restored.monitor.label_stats("refund").observations == 0


def test_surviving_model_detects_label_drift_below_tier_budget(tmp_path):
    from stepdown.store import ShadowStateStore

    store = ShadowStateStore(tmp_path / "resume.db")

    def bind():
        monitor = ShadowMonitor(
            lambda text: text,
            1,
            0.01,
            0.05,
            100,
            labels=("affected", "healthy"),
            label_error_bounds={"affected": 0.90},
            tier_label_error_bounds={"model": {"affected": 0.02}},
        )
        monitor._bind(store, "policy")
        return monitor

    monitor = bind()
    for _ in range(99):
        monitor.sample("affected", "affected", "code")
    assert monitor.label_stats("affected").observations == 99
    for _ in range(101):
        monitor.sample("different", "healthy", "code")
    assert monitor.is_disabled("code")
    assert monitor.label_stats("affected").observations == 0

    def observe(monitor, start, stop):
        for index in range(start, stop):
            for _ in range(99):
                monitor.sample("healthy", "healthy", "model")
            monitor.sample("sibling" if index % 2 == 0 else "affected", "affected", "model")

    # Keep the first half in SQLite and resume in a new monitor instance.
    observe(monitor, 0, 50)
    restored = bind()
    assert restored.label_stats("affected").observations == 50
    assert not restored.label_stats("affected").disabled
    observe(restored, 50, 100)
    stats = restored.label_stats("affected")
    assert (stats.observations, stats.errors) == (100, 50)
    assert stats.disabled
    assert restored.is_disabled("label:affected")
    assert restored.stats("model").errors / restored.stats("model").observations < 0.01
    assert not restored.is_disabled("model")
