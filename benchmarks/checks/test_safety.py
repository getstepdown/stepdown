"""Offline regression checks for spend gates, leakage and metric denominators."""

import json
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from benchmarks.datasets import load, normalize
from benchmarks.metrics import measure, upper_bound
from benchmarks.teachers.anthropic import AnthropicTeacher, TeacherFailure


def teacher(tmp_path, model="claude-haiku-5-5"):
    return AnthropicTeacher(["a", "b"], model, tmp_path)


def test_cap_and_explicit_consent(tmp_path, monkeypatch):
    t = teacher(tmp_path)
    monkeypatch.setenv("STEPDOWN_MAX_USD", "5")
    with pytest.raises(PermissionError, match="exceeds"):
        t.authorize(5.01, True)
    with pytest.raises(PermissionError, match="--yes"):
        t.authorize(1)
    with pytest.raises(ValueError):
        t.authorize(float("nan"), True)
    with pytest.raises(PermissionError, match="finite cost envelope"):
        teacher(tmp_path, "claude-opus-5-5").authorize(1, True)


def test_no_network_before_authorization(tmp_path):
    t = teacher(tmp_path)
    with pytest.raises(PermissionError):
        t.label(["secret text"], ["a", "b"])
    assert t.client is None


def test_cache_binds_schema_model_prompt_input_and_repeat(tmp_path):
    t = teacher(tmp_path)
    keys = {
        t.key("text"),
        t.key("other"),
        t.key("text", "repeat-1"),
        teacher(tmp_path, "claude-opus-5-5").key("text"),
        AnthropicTeacher(["a", "c"], t.model_id, tmp_path).key("text"),
    }
    assert len(keys) == 5
    t.cache_dir.mkdir(exist_ok=True)
    (t.cache_dir / (t.key("text") + ".json")).write_text(json.dumps({"label": "a"}))
    assert t.estimate_cost(["text"]) == 0
    assert t.label(["text"], ["a", "b"]) == ["a"]


@pytest.mark.parametrize("reason", ["refusal", "max_tokens", "pause_turn"])
def test_reject_incomplete_outputs(tmp_path, reason):
    with pytest.raises(TeacherFailure):
        teacher(tmp_path)._parse(NS(stop_reason=reason, content=[]))


def test_reject_invalid_enum_and_discard_partial_prefallback_text(tmp_path):
    t = teacher(tmp_path)

    def text(x):
        return NS(type="text", text=x)

    with pytest.raises(TeacherFailure):
        t._parse(NS(stop_reason="end_turn", content=[text('{"label":"c"}')]))
    assert (
        t._parse(
            NS(
                stop_reason="end_turn",
                content=[text("partial"), NS(type="fallback"), text('{"label":"a"}')],
            )
        )
        == "a"
    )


def test_zero_coverage_is_undefined_not_zero_error():
    row = {
        "answer": "a",
        "teacher": "a",
        "truth": "a",
        "tier": "fallback",
        "latency_ms": 1,
    }
    result = measure([row], 0.01, 0.05, 0.02, 0.002)
    assert result["cheap_disagreement"] is None
    assert result["observed_test_exceedance"] is None
    assert result["modeled_savings"] == 0
    assert upper_bound(0, 0) is None
    assert upper_bound(0, 299) <= 0.01


def test_shadow_and_fallback_cost():
    rows = [
        {"answer": "a", "teacher": "a", "truth": "a", "tier": tier, "latency_ms": 1}
        for tier in ("model", "fallback")
    ]
    result = measure(rows, 0.01, 0.05, 0.02, 1)
    assert result["modeled_savings"] == pytest.approx(0.49)


def test_seeded_synthetic_splits_have_no_normalized_overlap():
    train, test, labels = load("smoke", 7)
    assert (train, test, labels) == load("smoke", 7)
    assert train != load("smoke", 8)[0]
    assert not {tuple(normalize(x)) for x, _ in train} & {tuple(normalize(x)) for x, _ in test}


def test_ag_news_never_downloads():
    with pytest.raises(ValueError, match="license"):
        load("ag_news")


def test_unordered_batch_results_and_resumption(tmp_path):
    t = teacher(tmp_path)
    submitted = []

    class Usage:
        def model_dump(self, **kwargs):
            return {"input_tokens": 10, "output_tokens": 2}

    class Response:
        def __init__(self, custom_id, label):
            self.custom_id = custom_id
            self.result = NS(
                type="succeeded",
                message=NS(
                    model=t.model_id,
                    usage=Usage(),
                    stop_reason="end_turn",
                    content=[NS(type="text", text=json.dumps({"label": label}))],
                ),
            )

        def model_dump_json(self):
            return "{}"

    class Batches:
        def create(self, **kwargs):
            submitted.append(kwargs)
            return NS(id="batch-test")

        def retrieve(self, batch_id):
            return NS(processing_status="ended")

        def results(self, batch_id):
            return [Response(t.key("second"), "b"), Response(t.key("first"), "a")]

    t.client = Mock(beta=NS(messages=NS(batches=Batches())))
    t.token_counts = {"first": 10, "second": 10}
    t.authorize(0, True)
    t.remaining = 0.01  # mocked accounting only; never a provider authorization
    assert t.label(["first", "second"], ["a", "b"]) == ["a", "b"]
    assert t.label(["first", "second"], ["a", "b"]) == ["a", "b"]
    assert len(submitted) == 1
    assert len(list(tmp_path.glob("*.response.json"))) == 2


def test_ambiguous_submission_never_resubmits(tmp_path):
    t = teacher(tmp_path)
    calls = []

    class Batches:
        def create(self, **kwargs):
            calls.append(kwargs)
            raise ConnectionError("uncertain POST")

    t.client = Mock(beta=NS(messages=NS(batches=Batches())))
    t.token_counts = {"first": 10}
    t.authorize(0, True)
    t.remaining = 0.01  # mocked accounting only; never a provider authorization
    with pytest.raises(TeacherFailure, match="uncertain"):
        t.label(["first"], ["a", "b"])
    with pytest.raises(TeacherFailure, match="Ambiguous"):
        t.label(["first"], ["a", "b"])
    assert len(calls) == 1


def test_bad_cached_enum_stops_before_provider_access(tmp_path):
    t = teacher(tmp_path)
    (tmp_path / (t.key("first") + ".json")).write_text('{"label":"invalid"}')
    with pytest.raises(TeacherFailure):
        t.label(["first"], ["a", "b"])
    assert t.client is None


def test_dataset_tampering_is_rejected_before_use(tmp_path):
    from benchmarks.datasets import ROOT

    source = ROOT / "data/banking77/train.csv"
    if not source.exists():
        pytest.skip("Dataset not downloaded; this check requires no network")
    target = tmp_path / "banking77"
    target.mkdir()
    (target / "train.csv").write_bytes(source.read_bytes() + b"corruption")
    with pytest.raises(ValueError, match="checksum"):
        load("banking77", data_dir=tmp_path)


def test_concurrent_cache_lock_prevents_submission(tmp_path):
    t = teacher(tmp_path)
    (tmp_path / ".labeling.lock").write_text("another-process")
    with pytest.raises(PermissionError, match="locked"):
        t.label(["first"], ["a", "b"])
    assert t.client is None


def test_default_budget_is_zero_and_live_anthropic_is_blocked(tmp_path, monkeypatch):
    monkeypatch.delenv("STEPDOWN_MAX_USD", raising=False)
    t = teacher(tmp_path)
    with pytest.raises(PermissionError, match="exceeds"):
        t.authorize(0.001, True)
    with pytest.raises(PermissionError, match="mocked clients only"):
        t.sdk()


def test_runner_rejects_provider_before_loading_or_planning(monkeypatch):
    from benchmarks import run

    monkeypatch.setattr(run, "load", Mock(side_effect=AssertionError("must not load")))
    with pytest.raises(PermissionError, match="only LabelTeacher"):
        run.main(["--teacher", "anthropic", "--yes", "--plan-only"])


def test_openai_mock_schema_and_failure_handling():
    from benchmarks.teachers.openai import OpenAITeacher

    client = Mock()
    client.responses.create.return_value = NS(
        status="completed", output=[], output_text='{"label":"a"}'
    )
    t = OpenAITeacher(["a", "b"], model_id="explicit-mocked-model", client=client)
    assert t.label(["text"], ["a", "b"]) == ["a"]
    request = client.responses.create.call_args.kwargs
    assert request["text"]["format"]["schema"]["properties"]["label"]["enum"] == [
        "a",
        "b",
    ]
    assert request["store"] is False
    client.responses.create.return_value = NS(status="incomplete", output=[], output_text="")
    with pytest.raises(ValueError, match="incomplete"):
        t.label(["text"], ["a", "b"])
    client.responses.create.return_value = NS(
        status="completed", output=[NS(content=[NS(type="refusal")])], output_text=""
    )
    with pytest.raises(ValueError, match="refused"):
        t.label(["text"], ["a", "b"])
    with pytest.raises(PermissionError, match="mocked clients only"):
        OpenAITeacher(["a"], "explicit-mocked-model").label(["text"], ["a"])
