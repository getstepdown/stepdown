"""Mock-only free-tier transport, quota and crash recovery checks."""

import json
from datetime import datetime
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest

from benchmarks.teachers.gemini import MODEL, GeminiTeacher, StopRun, tomorrow


def response(values=(0, 1), version=MODEL):
    return (
        200,
        json.dumps(
            {
                "modelVersion": version,
                "candidates": [
                    {"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(values)}]}}
                ],
            }
        ),
        None,
    )


def teacher(tmp_path, transport=None, **kwargs):
    return GeminiTeacher(
        ["a", "b"],
        tmp_path,
        transport=transport or Mock(return_value=response()),
        now=lambda: 1000,
        confirmed_free=True,
        **kwargs,
    )


def test_cache_and_received_response_survive_restart(tmp_path):
    transport = Mock(return_value=response())
    t = teacher(tmp_path, transport)
    t.plan(["one", "two", "one"])
    assert t.advance()
    assert t.label(["one", "two"], ["a", "b"]) == ["a", "b"]
    assert not t.advance()
    t.close()
    again = teacher(tmp_path, transport)
    again.plan(["one", "two"])
    assert not again.advance()
    assert transport.call_count == 1
    assert again.progress()["response_count"] == 1
    again.close()


def test_no_generation_before_free_tier_confirmation(tmp_path):
    send = Mock()
    t = GeminiTeacher(["a", "b"], tmp_path, transport=send)
    t.plan(["one"])
    with pytest.raises(StopRun, match="need confirmation"):
        t.advance()
    send.assert_not_called()
    t.close()


def test_network_failures_retry_after_backoff_and_survive_restart(tmp_path):
    send = Mock(side_effect=[TimeoutError, OSError("wifi down"), response()])
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with pytest.raises(StopRun, match="Network interruption") as first:
        t.advance()
    assert first.value.resume_at > t.now()
    t.close()
    replay = teacher(tmp_path, send)
    replay.now = lambda: first.value.resume_at + 1
    with pytest.raises(StopRun, match="Network interruption") as second:
        replay.advance()
    replay.now = lambda: second.value.resume_at + 1
    assert replay.advance()
    assert replay.label(["one", "two"], ["a", "b"]) == ["a", "b"]
    assert not replay.advance()
    assert send.call_count == 3
    assert replay.db.execute("SELECT COUNT(*) FROM transport_errors").fetchone()[0] == 2
    replay.close()


def test_crashed_inflight_request_is_recovered_not_permanently_blocked(tmp_path):
    send = Mock(return_value=response())
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with t.db:
        t.db.execute("UPDATE requests SET state='inflight', attempts=1")
    with pytest.raises(StopRun, match="Recovering interrupted") as wait:
        t.advance()
    send.assert_not_called()
    t.now = lambda: wait.value.resume_at + 1
    assert t.advance()
    assert t.progress()["cached_labels"] == 2
    t.close()


def test_parse_crash_reuses_journaled_response(tmp_path, monkeypatch):
    send = Mock(return_value=response())
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    monkeypatch.setattr(t, "_receive", Mock(side_effect=RuntimeError("simulated crash")))
    with pytest.raises(RuntimeError):
        t.advance()
    t.close()
    replay = teacher(tmp_path, send)
    assert replay.advance()
    assert send.call_count == 1
    assert replay.label(["one", "two"], ["a", "b"]) == ["a", "b"]
    replay.close()


@pytest.mark.parametrize(
    "quota,daily",
    [
        ("GenerateRequestsPerDayPerProjectPerModel-FreeTier", True),
        ("GenerateContentRequestsPerMinutePerProject-FreeTier", False),
    ],
)
def test_429_pause_persists_and_is_not_bypassed_by_restart(tmp_path, quota, daily):
    raw = json.dumps(
        {
            "error": {
                "details": [
                    {"violations": [{"quotaId": quota, "quotaValue": "500"}]},
                    {"retryDelay": "120s"},
                ]
            }
        }
    )
    send = Mock(return_value=(429, raw, "150"))
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with pytest.raises(StopRun) as paused:
        t.advance()
    resume = paused.value.resume_at
    assert t.get("observed_quota_limits")[quota] == "500"
    assert resume >= (tomorrow(1000) if daily else 1150)
    t.close()
    replay = teacher(tmp_path, send)
    with pytest.raises(StopRun) as persisted:
        replay.advance()
    assert persisted.value.resume_at == resume
    assert send.call_count == 1
    replay.close()


@pytest.mark.parametrize(
    "code,raw",
    [
        (402, {"error": {"message": "Payment required"}}),
        (429, {"error": {"message": "paid_tier request quota"}}),
    ],
)
def test_paid_tier_blocks_permanently(tmp_path, code, raw, monkeypatch):
    secret = "test-secret-not-a-real-key"
    monkeypatch.setenv("GEMINI_API_KEY", secret)
    raw["error"]["credential_echo"] = secret
    send = Mock(return_value=(code, json.dumps(raw), None))
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with pytest.raises(StopRun, match="paid-tier"):
        t.advance()
    with pytest.raises(StopRun, match="paid-tier"):
        t.advance()
    assert send.call_count == 1
    t.close()
    assert secret.encode() not in (tmp_path / "journal.sqlite3").read_bytes()


@pytest.mark.parametrize("values", [[0], [0, 5], [True, 1], {"label": "a"}])
def test_invalid_output_cached_without_requery_or_label_fallback(tmp_path, values):
    send = Mock(return_value=response(values))
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with pytest.raises(StopRun, match="invalid labels"):
        t.advance()
    with pytest.raises(StopRun, match="invalid labels"):
        t.advance()
    assert send.call_count == 1
    assert t.progress()["cached_labels"] == 0
    t.close()


def test_plan_cannot_change_or_mix_train_and_test(tmp_path):
    t = teacher(tmp_path)
    t.plan(["one", "two"], partition="train")
    with pytest.raises(StopRun, match="partition changed"):
        t.plan(["two", "one"], partition="train")
    with pytest.raises(StopRun, match="must not overlap"):
        t.plan(["one"], partition="test")
    with pytest.raises(StopRun, match="Another worker"):
        teacher(tmp_path)
    t.close()


def test_model_revision_is_not_mixed(tmp_path):
    send = Mock(side_effect=[response([0]), response([1], "different-revision")])
    t = teacher(tmp_path, send)
    t.plan(["one", "two"], batch_size=1)
    assert t.advance()
    t.now = lambda: 2000
    with pytest.raises(StopRun, match="model version changed"):
        t.advance()
    assert t.progress()["cached_labels"] == 1
    t.close()


def test_daily_reset_is_pacific_midnight_across_dst():
    pacific = ZoneInfo("America/Los_Angeles")
    current = datetime(2026, 3, 8, 0, tzinfo=pacific)
    assert tomorrow(current.timestamp()) - current.timestamp() == 23 * 3600


def test_benchmark_uses_llm_training_labels_and_reports_true_error(tmp_path, monkeypatch):
    from types import SimpleNamespace as NS

    import benchmarks.gemini_benchmark as runner
    from benchmarks.gemini_benchmark import cases, evaluate

    train = [("train-a", "a"), ("train-b", "b"), ("train-c", "c")]
    test = [("test-a", "a"), ("test-b", "b"), ("test-c", "c")]
    labels = ["a", "b", "c"]
    shifted = {x: labels[(labels.index(y) + 1) % 3] for x, y in train + test}
    captured = []

    def compile_policy(name, logged, **kwargs):
        captured.append(logged)
        return NS(
            report=NS(thresholds={}),
            route_batch=lambda texts: [
                NS(answer=shifted[x], tier="model", latency_ms=1) for x in texts
            ],
        )

    monkeypatch.setattr(runner.sd, "compile_step", compile_policy)
    fake = NS(
        prompt_hash="mock-prompt",
        progress=lambda: {"model_version": "mock-version"},
        label=lambda texts, _: [shifted[x] for x in texts],
    )
    args = NS(out=tmp_path, embedding_model=None, encoding_cache=None, teacher_model=MODEL)
    hardware = dict(machine_id="unit", hostname="offline", cpu="mock", gpu="unused")
    manifest = dict(hardware=hardware, source_sha256="mock")
    evaluate(args, "toy", (train, test, labels), fake, manifest)
    row = json.loads((tmp_path / "toy/iid-0-0.01.json").read_text())
    assert captured[0] == [(x, shifted[x]) for x, _ in train]
    assert row["cheap_disagreement"] == 0
    assert row["cheap_error_truth"] == row["error_truth"] == row["teacher_error"] == 1
    # A complete resume cannot fit or ask for fresh teacher responses.
    monkeypatch.setattr(runner.sd, "compile_step", Mock(side_effect=AssertionError("refit")))
    evaluate(args, "toy", (train, test, labels), fake, manifest)
    for _, pool, _, held in cases(train, test, labels, shifted, 0):
        assert not any(y in held or shifted[x] in held for x, y in pool)


def test_clean_503_rejection_backs_off_without_repeating_a_success(tmp_path):
    raw = json.dumps({"error": {"status": "UNAVAILABLE", "message": "High demand; retry later"}})
    send = Mock(side_effect=[(503, raw, None), response()])
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with pytest.raises(StopRun, match="Transient service error") as pause:
        t.advance()
    t.now = lambda: pause.value.resume_at + 1
    assert t.advance()
    assert not t.advance()
    assert send.call_count == 2
    assert t.progress()["response_count"] == 2
    assert t.progress()["cached_labels"] == 2
    t.close()


def test_selected_free_model_is_recorded_and_bound_to_cache(tmp_path):
    model = "gemini-3.5-flash-lite"
    t = GeminiTeacher(
        ["a", "b"],
        tmp_path,
        model_id=model,
        confirmed_free=True,
        transport=Mock(return_value=response([0, 1], model)),
    )
    t.plan(["one", "two"])
    assert t.advance()
    assert t.progress()["model"] == t.progress()["model_version"] == model
    t.close()
    with pytest.raises(ValueError, match="cache identity differs"):
        teacher(tmp_path)


def test_transport_targets_selected_free_model_only(monkeypatch):
    import benchmarks.teachers.gemini as adapter

    fake_response = Mock()
    fake_response.__enter__ = Mock(return_value=fake_response)
    fake_response.__exit__ = Mock(return_value=False)
    fake_response.code = 200
    fake_response.read.return_value = b"{}"
    fake_response.headers.get.return_value = None
    opener = Mock(open=Mock(return_value=fake_response))
    monkeypatch.setattr(adapter.urllib.request, "build_opener", Mock(return_value=opener))
    monkeypatch.setenv("GEMINI_API_KEY", "unit-test-fake-key")
    adapter.request_content({}, "gemini-3.5-flash-lite")
    req = opener.open.call_args.args[0]
    assert req.full_url.endswith("/models/gemini-3.5-flash-lite:generateContent")
    assert "unit-test-fake-key" not in req.full_url
    with pytest.raises(StopRun, match="allowlist"):
        adapter.request_content({}, "gemini-paid-model")
    assert opener.open.call_count == 1


def test_replanning_reuses_cached_answers_and_ignores_superseded_requests(tmp_path):
    send = Mock(return_value=response([0]))
    t = teacher(tmp_path, send)
    t.plan(["one"], partition="old")
    assert t.advance()
    with t.db:
        t.db.execute("DELETE FROM meta WHERE key LIKE 'plan_%'")
        t.db.execute("DELETE FROM planned_inputs")
    t.plan(["one", "two"], partition="new", batch_size=100)
    pending = t.db.execute("SELECT texts FROM requests WHERE state='pending'").fetchall()
    assert [json.loads(r[0]) for r in pending] == [["two"]]
    t.plan(["one", "two"], partition="new", batch_size=100)
    assert t.db.execute("SELECT COUNT(*) FROM requests").fetchone()[0] == 2
    t.close()


def test_many_prior_failures_do_not_turn_minute_quota_into_daily_stop(tmp_path):
    raw = json.dumps(
        {
            "error": {
                "details": [
                    {"violations": [{"quotaId": "RequestsPerMinute-FreeTier", "quotaValue": "15"}]}
                ]
            }
        }
    )
    t = teacher(tmp_path, Mock(return_value=(429, raw, None)))
    t.plan(["one", "two"])
    with t.db:
        t.db.execute("UPDATE requests SET attempts=10")
    with pytest.raises(StopRun, match="Minute quota") as wait:
        t.advance()
    assert wait.value.resume_at < tomorrow(t.now())
    t.close()


def test_migration_preserves_answers_and_reactivates_matching_unfinished_tail(
    tmp_path, monkeypatch
):
    import benchmarks.gemini_migrate as migration

    old, new = tmp_path / "old", tmp_path / "new"
    old.mkdir()
    (old / "free-confirmation.json").write_text("{}")
    model = "gemini-3.5-flash-lite"
    for name in ("banking77", "clinc150"):
        t = GeminiTeacher(
            ["a", "b"],
            old / name,
            model_id=model,
            confirmed_free=True,
            transport=Mock(return_value=response([0, 1], model)),
            now=lambda: 1000,
        )
        t.plan(["one", "two"], partition="train")
        assert t.advance()
        t.plan(["three", "four"], partition="test")
        with t.db:
            t.db.execute("UPDATE requests SET state='inflight' WHERE state='pending'")
        t.close()
    monkeypatch.setattr(
        migration,
        "load",
        lambda *a, **k: (
            [("one", "a"), ("two", "b"), ("five", "a")],
            [("three", "a"), ("four", "b")],
            ["a", "b"],
        ),
    )
    result = migration.migrate(old, new, tmp_path / "no-probes", tmp_path, batch_size=100)
    assert all(x["original_cached"] == x["now_cached"] == 2 for x in result["datasets"].values())
    t = GeminiTeacher(["a", "b"], new / "banking77", model_id=model, transport=Mock())
    assert t.label(["one", "two"], ["a", "b"]) == ["a", "b"]
    pending = [
        json.loads(r[0]) for r in t.db.execute("SELECT texts FROM requests WHERE state='pending'")
    ]
    assert sorted(pending) == sorted([["five"], ["three", "four"]])
    t.close()


@pytest.mark.parametrize("code", [200, 502, 503, 504])
def test_partial_or_html_network_response_is_cached_then_retried(tmp_path, code):
    send = Mock(side_effect=[(code, "<html>connection dropped</html>", None), response()])
    t = teacher(tmp_path, send)
    t.plan(["one", "two"])
    with pytest.raises(StopRun, match="Incomplete network") as pause:
        t.advance()
    t.now = lambda: pause.value.resume_at + 1
    assert t.advance()
    assert t.progress()["cached_labels"] == 2
    assert t.progress()["response_count"] == 2
    t.close()


def test_public_results_remove_nested_identifiers_and_batched_latency():
    from benchmarks.gemini_benchmark import public_result

    raw = {
        "hardware": {"hostname": "private-host", "machine_id": "private-id", "cpu": "mock"},
        "rows": [{"machine": "private-host", "latency_model_p50_ms": 4434, "coverage": 0.2}],
        "latency_scope": "batch",
        "source_sha256": "source-digest",
        "compile_seconds": 10,
    }
    assert public_result(raw) == {
        "hardware": {"cpu": "mock"},
        "rows": [{"coverage": 0.2}],
        "source_sha256": "source-digest",
        "compile_seconds": 10,
    }
    assert raw["hardware"]["hostname"] == "private-host"


@pytest.mark.parametrize("count", [0, 1, 2, 3])
def test_conditional_means_show_contributing_seed_count(count):
    from benchmarks.gemini_benchmark import mean

    group = [{"error": 0.01 if seed < count else None} for seed in range(3)]
    result = mean(group, "error")
    if count == 0:
        assert result == "undefined / N/A"
    elif count < 3:
        assert result == f"1.00% ± 0.00% ({count} of 3 seeds)"
    else:
        assert result == "1.00% ± 0.00%"
