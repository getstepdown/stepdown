"""End-to-end compilation, routing, evaluation and monitoring."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import replace
from random import Random
from threading import Event

import pytest
from conftest import model_rows, rule_rows

from stepdown import (
    Abstain,
    NotEnoughData,
    Record,
    ShadowMonitor,
    Step,
    compile_step,
    evaluate,
    load,
)
from stepdown.compiler import _out_of_fold_scores
from stepdown.split import split_records


def test_compile_route_report_and_fallback_logging(tmp_path):
    teacher_calls = []

    def teacher(text):
        teacher_calls.append(text)
        return "real answer"

    classifier = Step(
        "tickets", teacher, tmp_path / "log.jsonl", lambda text: text.replace("!", "")
    )
    classifier.record((row.input, row.output) for row in rule_rows())
    classifier.record([("track my package 0", "unknown"), ("one word", "rare")])
    compiled = classifier.compile(target_error=0.08, shadow_rate=0, seed=2)
    rule = compiled.route("ＴRACK—MY PACKAGE 90001!")
    assert (rule.answer, rule.tier, rule.code_path, rule.reason) == (
        "shipping",
        "code",
        "rule",
        None,
    )
    assert rule.latency_ms >= 0
    exact_text, exact_label = next(iter(compiled._code.exact.items()))
    assert compiled.route(exact_text).code_path == "exact"
    assert compiled(exact_text) == exact_label
    fallback = compiled.route("what?!")
    assert (fallback.answer, fallback.tier, fallback.reason) == (
        "real answer",
        "fallback",
        "model_not_certified",
    )
    assert teacher_calls == ["what?!"]
    last = list(classifier.store)[-1]
    assert last.input == "what?"
    assert last.meta["source"] == "fallback"
    report = compiled.report
    assert report.coverage > 0.99
    assert report.teacher_inconsistency == pytest.approx(1 / 1602)
    assert report.label_counts.get("rare", 0) <= 1
    assert report.tiers["fallback"].disagreement is None
    assert report.tiers["cheap"].upper_bound <= 0.08
    assert report.to_dict()["tiers"]["code"]["accepted"] > 0
    assert "Repeated inputs retain their frequency" in report.to_markdown()
    assert report.estimate_savings(100, 1) == pytest.approx(report.coverage * 100)
    with pytest.raises(ValueError):
        report.estimate_savings(-1, 0)


def test_compiler_has_actionable_errors_and_safe_fallback():
    with pytest.raises(NotEnoughData, match="at least 200"):
        compile_step("missing", [])
    with pytest.raises(ValueError, match="valid error"):
        compile_step("invalid", [], confidence=1)
    compiled = compile_step("thin", rule_rows(200), target_error=0.01, shadow_rate=0)
    assert compiled.report.coverage == 0
    assert any("zero disagreements" in warning for warning in compiled.report.warnings)
    assert any("Code disabled" in warning for warning in compiled.report.warnings)
    assert compiled.report.tiers["cheap"].upper_bound is None
    with pytest.raises(Abstain, match="model_not_certified") as abstain:
        compiled.route("track my package")
    assert abstain.value.reason == "model_not_certified"


def test_calibrated_model_rejects_held_out_classes(model_compiled):
    known = model_compiled.route("please refund refund refund case99999")
    assert known.tier == "model" and known.answer == "refund"
    assert known.confidence > 0.9
    assert known.novelty_p is not None
    assert model_compiled.report.tiers["model"].accepted > 0
    assert model_compiled.report.tiers["model"].upper_bound == model_compiled.report.target_error
    assert "Model confidence" in model_compiled.report.to_markdown()
    held_out = [
        (f"please {word} form{index} {word} account{index}", word)
        for word in ("password reset", "close account")
        for index in range(60)
    ]
    rejected = 0
    for text, _ in held_out:
        try:
            model_compiled.route(text)
        except Abstain as abstain:
            assert abstain.reason in {"novel_input", "no_neighbor_overlap", "low_confidence"}
            rejected += 1
    assert rejected / len(held_out) >= 0.95
    assert evaluate(model_compiled, held_out, 1).coverage <= 0.05


def test_evaluate_teacher_errors_and_shadow_cost(rule_compiled):
    report = replace(rule_compiled.report, shadow_rate=0.1)
    compiled = type(rule_compiled)(
        rule_compiled.name,
        rule_compiled._code,
        None,
        None,
        None,
        report,
        "dummy",
    )
    pairs = [("track my package", "shipping"), ("request a refund", "shipping"), ("unseen", "real")]
    result = evaluate(compiled, pairs, 2, 0.25, ("shipping", "refund", "other"))
    assert result.coverage == pytest.approx(2 / 3)
    assert result.added_error == pytest.approx(1 / 3)
    assert result.cheap_path_disagreement == 0.5
    assert result.per_tier["model"].disagreement is None
    assert result.per_tier["fallback"].disagreement == 0
    assert result.per_tier["code"].p95_latency_ms >= result.per_tier["code"].p50_latency_ms
    assert result.baseline_cost == 6
    assert result.estimated_cost == pytest.approx(2.9)
    assert result.cost_savings == pytest.approx(3.1)
    assert result.savings_fraction == pytest.approx(3.1 / 6)
    assert result.teacher_error == pytest.approx(2 / 3)
    assert result.compiled_error == pytest.approx(1 / 3)
    assert result.added_error_vs_ground_truth == pytest.approx(-1 / 3)
    assert result.to_dict()["per_tier"]["code"]["disagreements"] == 1
    assert evaluate(compiled, [], 0, ground_truth=[]).added_error_vs_ground_truth is None
    with pytest.raises(ValueError, match="Ground truth"):
        evaluate(compiled, pairs, 1, ground_truth=["short"])
    with pytest.raises(ValueError, match="Costs"):
        evaluate(compiled, pairs, float("nan"))


def test_shadow_monitor_observes_drift_disables_and_logs(tmp_path):
    answer = "refund"
    alerts = []

    def teacher(text):
        return answer

    classifier = Step("tickets", teacher, tmp_path / "logs.db")
    classifier.record((row.input, row.output) for row in rule_rows())
    compiled = classifier.compile(target_error=0.15, shadow_rate=1)
    assert compiled.monitor is not None
    compiled.monitor.on_disable = lambda tier, stats: alerts.append((tier, stats))
    assert compiled.route("request a refund").shadowed
    assert compiled.monitor.stats("code").observations == 1
    for _ in range(compiled.monitor.window):
        assert compiled.route("request a refund").tier == "code"
    assert not compiled.monitor.is_disabled("code")
    assert compiled.monitor.stats("model").upper_bound is None
    answer = "different"
    for _ in range(compiled.monitor.window):
        result = compiled.route("request a refund")
        if result.tier == "fallback":
            break
    assert result.answer == "different"
    assert result.reason == "code_disabled_by_monitor"
    assert {tier for tier, _ in alerts} == {"code", "label:refund"}
    assert alerts[0][0] == "code" and alerts[0][1].lower_bound > 0.15
    snapshot = list(classifier.store)
    assert any(row.meta.get("source") == "shadow" for row in snapshot)
    assert snapshot[-1].meta["source"] == "fallback"
    saved = tmp_path / "checkpoint"
    compiled.save(saved)
    restored = load(saved, teacher)
    assert restored.monitor is not None and restored.monitor.is_disabled("code")
    assert restored.route("request a refund").reason == "code_disabled_by_monitor"


def test_monitor_dispatch_and_rate_zero():
    callbacks = []
    monitor = ShadowMonitor(lambda text: text, 1, 0.3, 0.05, 12)
    assert monitor.sample("a", "a", "model", dispatch=callbacks.append)
    assert monitor.stats("model").observations == 0
    callbacks[0]()
    assert monitor.stats("model").observations == 1
    quiet = ShadowMonitor(lambda text: pytest.fail("unexpected teacher call"), 0, 0.3, 0.05, 12)
    assert not quiet.sample("a", "a", "code")
    with pytest.raises(ValueError):
        ShadowMonitor(lambda text: text, 2, 0.3, 0.05, 12)


def test_model_monitor_disable_and_evaluation_does_not_shadow():
    rows = list(model_rows())
    observations = []

    def teacher(text):
        observations.append(text)
        return "refund"

    compiled = compile_step(
        "model monitored", rows, fallback=teacher, target_error=0.12, shadow_rate=1
    )
    text = "please refund refund refund case99999"
    assert evaluate(compiled, [(text, "refund")], 1).estimated_cost == 1
    assert observations == []
    compiled.monitor = ShadowMonitor(lambda _: "wrong", 1, 0.12, 0.05, 5)
    for _ in range(compiled.monitor.window):
        assert compiled.route(text).shadowed
    assert compiled.route(text).reason == "model_disabled_by_monitor"


def test_joint_certification_keeps_model_partition_fixed():
    records = [*rule_rows(), *model_rows()]
    policy = compile_step(
        "joint", records, fallback=lambda _: "teacher", target_error=0.15, shadow_rate=0, seed=12
    )
    assert policy.report.tiers["code"].accepted > 0
    assert policy.report.tiers["model"].accepted > 0
    assert policy.report.tiers["cheap"].upper_bound == 0.15
    code = "request a refund 80000"
    model = "please refund refund refund case99999"
    assert policy.route(code).tier == "code"
    assert policy.route(model).tier == "model"
    same = compile_step(
        "joint",
        records,
        fallback=lambda _: "teacher",
        target_error=0.15,
        shadow_rate=0,
        seed=12,
    )
    assert same.report == policy.report
    assert same._data_hash == policy._data_hash
    jobs = []
    policy.monitor = ShadowMonitor(lambda _: "wrong", 1, 0.15, 0.05, 5, dispatch=jobs.append)
    for _ in range(policy.monitor.window):
        assert policy.route(code).shadowed
        assert not policy.monitor.is_disabled("code")
        jobs.pop()()
    assert policy.route(code).reason == "code_disabled_by_monitor"
    assert policy.route(model).tier == "model"


def test_certification_counts_exact_only_repeated_requests(tmp_path):
    rows = [Record("hot", "yes"), Record("cold", "no")] * 500
    # Distinct request objects preserve the independent split positions below.
    rows = [Record(row.input, row.output) for row in rows]
    compiled = compile_step("repeats", rows, target_error=0.03, shadow_rate=0)
    report = compiled.report
    assert report.unique_inputs == 2
    assert report.certification_unit == "request"
    assert report.tiers["code"].accepted == report.certification_records == 225
    assert report.rules == 0
    assert compiled.route("HOT!").code_path == "exact"

    compiled.save(tmp_path)
    assert load(tmp_path).route("HOT!").code_path == "exact"

    compiled.monitor = ShadowMonitor(lambda _: "no", 1, 0.03, 0.05, 5)
    for _ in range(compiled.monitor.window):
        assert compiled.route("hot").tier == "code"
    disabled_path = tmp_path / "disabled"
    compiled.save(disabled_path)
    with pytest.raises(Abstain, match="code_disabled_by_monitor"):
        load(disabled_path).route("HOT!")

    # Keep the training rows fixed and make the same high-frequency input
    # disagree 15% of the time in the independent certification positions.
    _, held_out = split_records(rows)
    bad = {id(row) for row in held_out[75:110]}
    noisy = [Record(row.input, "no") if id(row) in bad else row for row in rows]
    rejected = compile_step("repeats", noisy, target_error=0.03, shadow_rate=0)
    assert rejected.report.tiers["code"].test_upper_bound > 0.03
    with pytest.raises(Abstain):
        rejected.route("hot")


def test_planning_scores_requests_unseen_by_the_fold_model():
    rows = [Record(f"token{i}", f"label{i}") for i in range(10)]
    out_of_fold = _out_of_fold_scores(rows, 0, 5, 1, False, None)
    assert {teacher for _, teacher in out_of_fold} == {row.output for row in rows}
    assert len(out_of_fold) == len(rows)
    assert all(
        score is not None and not score.supported and score.label != teacher
        for score, teacher in out_of_fold
    )


def test_exact_first_uses_all_held_out_requests_and_never_retries_after_failure(monkeypatch):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    rows = [
        Record("unlock account" if i % 2 else "replace card", "unlock" if i % 2 else "card")
        for i in range(1000)
    ]
    options = {"calib_fraction": 0.5, "small_data": "exact_first", "shadow_rate": 0}
    baseline = compile_step("support", rows, **options)
    report = baseline.report
    assert report.novelty_records == 0 and report.certification_records == 500
    assert report.tiers["code"].accepted == 500 and report.rules == 0
    assert baseline.route("replace card").code_path == "exact"
    with pytest.raises(Abstain):
        baseline.route("replace a card")

    _, held_out = split_records(rows, 0.5, 0)
    changed = {id(row) for row in held_out[::10]}
    noisy = [Record(row.input, "unknown") if id(row) in changed else row for row in rows]
    rejected = compile_step("support", noisy, **options)
    assert rejected.report.novelty_records == 0
    assert rejected.report.tiers["code"].test_upper_bound > 0.01
    assert rejected.report.coverage == 0
    with pytest.raises(ValueError, match="small_data"):
        compile_step("support", rows, small_data="other")


def test_shadow_monitor_keeps_healthy_tiers_enabled_across_windows():
    def teacher(text):
        return "wrong" if text == "error" else "right"

    disabled = 0
    for seed in range(60):
        rng = Random(seed)
        monitor = ShadowMonitor(teacher, 1, epsilon=0.01, delta=0.05, window=299)
        for _ in range(5000):
            monitor.sample("error" if rng.random() < 0.005 else "ok", "right", "code")
        disabled += monitor.is_disabled("code")
    assert disabled <= 3


def test_route_batch_vectorizes_and_preserves_order_under_concurrency(model_compiled, monkeypatch):
    model_compiled.fallback = lambda text: f"fallback: {text}"
    assert model_compiled._novelty is not None
    gate = model_compiled._novelty
    signals = gate.signals
    sizes = []

    def track(model, texts):
        sizes.append(len(texts))
        return signals(model, texts)

    monkeypatch.setattr(gate, "signals", track)
    texts = ["please refund refund refund case99999", "unseen content", "where is package"] * 10
    expected = [(route.answer, route.tier) for route in map(model_compiled.route, texts)]
    sizes.clear()
    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(model_compiled.route_batch, [texts] * 8))
    assert sizes == [len(texts)] * 8
    assert all([(route.answer, route.tier) for route in batch] == expected for batch in results)
    assert model_compiled.route_batch([]) == []


def test_batch_respects_shadow_disable_midway(rule_compiled):
    rule_compiled.fallback = lambda _: "teacher"
    rule_compiled.monitor = ShadowMonitor(lambda _: "teacher", 1, 0.02, 0.05, 1)
    results = rule_compiled.route_batch(["track my package 10000"] * 3)
    assert [result.tier for result in results] == ["code", "fallback", "fallback"]
    assert results[-1].reason == "code_disabled_by_monitor"


def test_async_teacher_and_nonblocking_shadow(tmp_path):
    async def exercise():
        started = asyncio.Event()
        release = asyncio.Event()

        async def teacher(text):
            if text != "unseen content":
                started.set()
                await release.wait()
            return "teacher"

        policy = compile_step(
            "async",
            rule_rows(),
            target_error=0.08,
            shadow_rate=1,
            async_fallback=teacher,
        )
        result = await asyncio.wait_for(policy.aroute("track my package 10000"), 2)
        assert result.tier == "code" and result.shadowed
        await asyncio.wait_for(started.wait(), 2)
        assert policy.monitor.stats("code").observations == 0
        assert (await policy.aroute("unseen content")).answer == "teacher"
        release.set()
        await policy.drain_shadow()
        assert policy.monitor.stats("code").errors == 1
        directory = tmp_path / "async"
        policy.save(directory)
        restored = load(directory, async_fallback=teacher)
        assert (await restored.aroute("unseen content")).answer == "teacher"

    asyncio.run(exercise())


def test_async_shadow_failure_does_not_fail_the_route(rule_compiled):
    async def exercise():
        seen = []
        asyncio.get_running_loop().set_exception_handler(lambda _loop, error: seen.append(error))

        def sync_teacher(_):
            raise RuntimeError("fixture error")

        rule_compiled.fallback = sync_teacher
        rule_compiled.monitor = ShadowMonitor(sync_teacher, 1, 0.02, 0.05, 10)
        result = await rule_compiled.aroute("track my package 10000")
        assert result.tier == "code"
        await rule_compiled.drain_shadow()
        assert "shadow observation failed" in seen[0]["message"]
        with pytest.raises(RuntimeError, match="fixture error"):
            await rule_compiled.aroute("unseen content")

    asyncio.run(exercise())


def test_persisted_monitor_resumes_partial_windows_and_shares_disables(tmp_path):
    policy = compile_step(
        "durable",
        rule_rows(),
        fallback=lambda _: "wrong",
        target_error=0.08,
        shadow_rate=1,
    )
    database = tmp_path / "requests.sqlite"
    policy.persist_monitor(database)
    artifact = tmp_path / "artifact"
    policy.save(artifact)
    before = policy.monitor.window // 2
    for _ in range(before):
        policy.route("track my package 10000")
    assert policy.monitor.stats("code").errors == before

    restored = load(artifact, fallback=lambda _: "wrong")
    restored.persist_monitor(database)
    assert restored.monitor.stats("code").errors == before
    for _ in range(restored.monitor.window - before):
        assert restored.route("track my package 10000").tier == "code"
    assert restored.monitor.is_disabled("code") and policy.monitor.is_disabled("code")
    assert policy.route("track my package 10000").tier == "fallback"
    again = load(artifact, fallback=lambda _: "wrong")
    again.persist_monitor(database)
    assert again.monitor.is_disabled("code")
    with pytest.raises(ValueError, match="before observing"):
        again.persist_monitor(database)


def test_timed_out_sync_fallback_can_return_unlogged_replacement(rule_compiled):
    release = Event()
    rule_compiled.fallback = lambda _: str(release.wait(2))
    recorded = []
    rule_compiled._log = lambda *row: recorded.append(row)
    rule_compiled.configure_fallback(
        timeout=0.01,
        on_fallback_error=lambda _, exc: type(exc).__name__,
    )
    try:
        route = rule_compiled.route("unseen content")
    finally:
        release.set()
    assert route.answer == route.fallback_error == "TimeoutError"
    assert route.fallback_latency_ms is not None and route.fallback_latency_ms > 0
    assert recorded == []
    with pytest.raises(ValueError, match="positive, finite"):
        rule_compiled.configure_fallback(timeout=0)


def test_async_timeout_is_propagated_by_default(rule_compiled):
    async def exercise():
        async def teacher(_):
            await asyncio.Event().wait()
            return "unreachable"

        rule_compiled.async_fallback = teacher
        rule_compiled.configure_fallback(timeout=0.01)
        with pytest.raises((asyncio.TimeoutError, TimeoutError)):
            await rule_compiled.aroute("unseen content")
        rule_compiled.configure_fallback(
            timeout=0.01,
            on_fallback_error=lambda *_: "replacement",
        )
        route = await rule_compiled.aroute("unseen content")
        assert route.answer == "replacement" and route.fallback_error == "TimeoutError"
        assert route.fallback_latency_ms is not None

    asyncio.run(exercise())


def test_hung_fallback_cannot_starve_other_steps():
    release = Event()
    started = Event()

    def slow(_):
        started.set()
        release.wait(3)
        return "slow"

    first = compile_step("slow", rule_rows(), fallback=slow, target_error=0.08, shadow_rate=0)
    second = compile_step(
        "fast",
        rule_rows(),
        fallback=lambda _: "fast",
        target_error=0.08,
        shadow_rate=0,
    )
    first.configure_fallback(timeout=0.05, max_concurrency=1)
    second.configure_fallback(timeout=0.3, max_concurrency=1)
    try:
        with pytest.raises(FutureTimeoutError):
            first.route("out of scope")
        assert started.is_set()
        assert second.route("out of scope").answer == "fast"
    finally:
        release.set()


def test_async_shadow_capacity_and_recovery_answers_are_not_observations():
    async def exercise():
        release = asyncio.Event()
        calls = []

        async def teacher(text):
            calls.append(text)
            await release.wait()
            raise RuntimeError("teacher failed")

        policy = compile_step(
            "bounded",
            rule_rows(),
            target_error=0.08,
            shadow_rate=1,
            async_fallback=teacher,
        )
        policy.configure_shadow(max_pending=2)
        policy.configure_fallback(on_fallback_error=lambda *_: "recovery")
        errors = []
        asyncio.get_running_loop().set_exception_handler(lambda _, event: errors.append(event))
        local = await asyncio.gather(*(policy.aroute("track my package 10000") for _ in range(8)))
        assert sum(r.shadowed for r in local) == 2
        assert policy.shadow_dropped == 6
        assert len(calls) == 2
        release.set()
        await policy.drain_shadow()
        assert len(errors) == 2 and policy.monitor.stats("code").observations == 0
        route = await policy.aroute("out of scope")
        assert route.answer == "recovery"
        assert policy.monitor.stats("code").observations == 0

    asyncio.run(exercise())
