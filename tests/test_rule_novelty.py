"""Phrase familiarity is identical in certification, runtime and saved artifacts."""

import json

import pytest
from conftest import rule_rows
from test_embedding import _FixtureEncoder

from stepdown import ArtifactVersionError, NotEnoughData, Record, compile_step, load
from stepdown.artifact import read_manifest
from stepdown.gate import NoveltyGate, Thresholds
from stepdown.normalize import normalize
from stepdown.split import split_records
from stepdown.tiers.rules import CodeTier, Rule


class _NovelEncoder(_FixtureEncoder):
    def encode(self, texts):
        features = super().encode(texts)
        for index, text in enumerate(texts):
            if "alien" in text:
                features[index] = (0.0, 0.0, 1.0)
            elif "track my package" in text:
                features[index] = (0.0, 1.0, 0.0)
        return features


def test_novel_rule_falls_through_and_rule_only_artifact_roundtrips(monkeypatch, tmp_path):
    assets = tmp_path / "encoder"
    assets.mkdir()
    for filename in ("model.onnx", "tokenizer.json"):
        (assets / filename).write_text("fixture")
    encoder = _NovelEncoder(assets)
    policy = compile_step(
        "rules",
        rule_rows(),
        target_error=0.08,
        shadow_rate=0,
        _prepared_encoder=encoder,
        fallback=lambda _: "teacher",
    )
    assert policy.report.code_enabled
    assert policy._thresholds is None  # The model is retained solely to guard rules.
    familiar = "request a refund 999999"
    novel = "alien request a refund 999999"
    assert policy._code.predict(novel) == ("refund", "rule")
    assert policy.route(familiar).code_path == "rule"
    assert policy.route(novel).tier == "fallback"
    assert [r.answer for r in policy.route_batch([familiar, novel])] == ["refund", "teacher"]

    exact = next(iter(policy._code.exact))
    with monkeypatch.context() as patch:
        patch.setattr(encoder, "encode", lambda _: pytest.fail("Exact lookup invoked novelty"))
        assert policy.route(exact).code_path == "exact"

    target = tmp_path / "artifact"
    policy.save(target)
    monkeypatch.setattr("stepdown.artifact.LocalEncoder", _NovelEncoder)
    restored = load(target, fallback=lambda _: "teacher", allow_custom_encoder=True)
    assert read_manifest(target)["format_version"] == 5
    assert restored._thresholds is None and restored._model is not None
    assert restored.route(familiar).code_path == "rule"
    assert restored.route(novel).tier == "fallback"
    assert [r.answer for r in restored.route_batch([familiar, novel])] == ["refund", "teacher"]

    # A format downgrade must fail closed even if payload hashes remain valid.
    manifest_path = target / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["format_version"] = 2
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ArtifactVersionError, match="Unexpected code"):
        load(target, allow_custom_encoder=True)
    manifest["format_version"] = 5
    del manifest["rule_thresholds"]
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ArtifactVersionError, match="rule_thresholds"):
        load(target, allow_custom_encoder=True)


def test_rule_must_agree_with_supported_model_label(tmp_path):
    encoder = _FixtureEncoder(tmp_path)
    rows = list(rule_rows())
    policy = compile_step(
        "rules", rows, target_error=0.08, shadow_rate=0, _prepared_encoder=encoder
    )
    code = CodeTier({}, (Rule("request a refund", "shipping", 1, 100),))
    text = "request a refund 999999"
    assert code.predict(text) == ("shipping", "rule")
    assert policy._novelty.filter_rules(policy._model, code, [text], Thresholds(0, 0)) == [None]


def test_code_is_recertified_on_gated_matches(monkeypatch):
    original = NoveltyGate.filter_rules

    def gate(self, model, code, texts, thresholds):
        answers = original(self, model, code, texts, thresholds)
        return [
            None if answer and answer[1] == "rule" and int(text.split()[-1]) % 7 == 0 else answer
            for text, answer in zip(texts, answers, strict=True)
        ]

    monkeypatch.setattr(NoveltyGate, "filter_rules", gate)
    rows = list(rule_rows())
    policy = compile_step("gated", rows, target_error=0.08, shadow_rate=0)
    _, calibration = split_records(rows)
    held = calibration[policy.report.novelty_records :]
    raw = [policy._code.predict(row.normalized_input) for row in held]
    deployed = [policy._code_result(row.normalized_input) for row in held]
    accepted = sum(answer is not None for answer in deployed)
    assert 0 < accepted < sum(answer is not None for answer in raw)
    assert policy.report.tiers["code"].accepted == accepted
    assert policy.report.tiers["code"].errors == 0
    assert policy.report.tiers["code"].upper_bound <= 0.08
    assert policy._cheap_many([row.normalized_input for row in held]) == [
        policy._cheap(row.normalized_input) for row in held
    ]


def test_disabled_gated_partition_cannot_reroute_through_model(monkeypatch):
    policy = compile_step("rules", rule_rows(), target_error=0.08, shadow_rate=0)
    policy._disabled_tiers = ("code",)
    text = "request a refund 999999"
    assert policy._code_result(normalize(text))[-1] == "code_disabled_by_monitor"
    monkeypatch.setattr(policy, "_predict_model", lambda _: pytest.fail("Reused code partition"))
    assert policy._cheap(normalize(text))[-1] == "code_disabled_by_monitor"


@pytest.mark.parametrize("schema", [None, {"type": "string", "enum": ["yes", "no"]}])
@pytest.mark.parametrize("size", [1, 199, 200])
def test_one_answer_refusal_does_not_echo_sensitive_labels(schema, size):
    label = "private customer outcome" if schema is None else "yes"
    with pytest.raises(
        NotEnoughData, match=f"{size} logged requests contain one distinct answer"
    ) as error:
        compile_step("one", [Record("input", label)] * size, output_schema=schema)
    assert label not in str(error.value)


def test_declared_unobserved_label_warning():
    rows = list(rule_rows())
    policy = compile_step(
        "enum",
        rows,
        target_error=0.08,
        output_schema={"type": "string", "enum": ["refund", "shipping", "missing"]},
    )
    assert "1 declared output labels have zero logged requests." in policy.report.warnings


def test_model_fallback_cannot_regain_rule_novelty_credit(monkeypatch):
    from dataclasses import replace

    policy = compile_step(
        "rules", rule_rows(), target_error=0.08, shadow_rate=0, fallback=lambda _: "teacher"
    )
    policy._rule_thresholds = Thresholds(0.9, 0.8)
    policy._thresholds = Thresholds(0.9, 0.8, 0.99, 0.3)
    original = NoveltyGate.score

    def score(self, prediction, distance):
        return replace(original(self, prediction, distance), confidence=0.999, novelty_p=0.5)

    monkeypatch.setattr(NoveltyGate, "score", score)
    text = "request a refund 999999"
    # This model confidence would normally receive the relaxed 0.3 novelty floor.
    prediction, distance = policy._novelty.signals(policy._model, [text])
    assert policy._novelty.score(prediction[0], distance[0]).rejection(policy._thresholds) is None
    assert policy._code_result(text) is None
    assert policy.route(text).tier == "fallback"
    assert policy.route_batch([text])[0].tier == "fallback"
    assert policy._cheap(text)[-1] == "novel_input"


def test_structured_field_rules_keep_the_gate_in_saved_parent(monkeypatch, tmp_path):
    assets = tmp_path / "encoder"
    assets.mkdir()
    for filename in ("model.onnx", "tokenizer.json"):
        (assets / filename).write_text("fixture")
    encoder = _NovelEncoder(assets)
    rows = [Record(row.input, json.dumps({"intent": row.output})) for row in rule_rows()]
    schema = {"type": "object", "properties": {"intent": {"enum": ["refund", "shipping"]}}}
    policy = compile_step(
        "structured",
        rows,
        output_schema=schema,
        target_error=0.08,
        shadow_rate=0,
        _prepared_encoder=encoder,
        fallback=lambda _: "teacher",
    )
    novel = "alien request a refund 999999"
    assert policy.report.coverage > 0.9
    assert policy.route(novel).tier == "fallback"
    target = tmp_path / "artifact"
    policy.save(target)
    monkeypatch.setattr("stepdown.artifact.LocalEncoder", _NovelEncoder)
    restored = load(target, fallback=lambda _: "teacher", allow_custom_encoder=True)
    assert restored.route(novel).tier == "fallback"
    assert json.loads(restored("request a refund 999999")) == {"intent": "refund"}
    assert read_manifest(target / "field-0")["format_version"] == 5


def test_legacy_unguarded_rule_artifact_requires_recertification(tmp_path):
    policy = compile_step("legacy", rule_rows(), target_error=0.08, shadow_rate=0)
    policy._rule_thresholds = None
    policy.save(tmp_path)
    assert read_manifest(tmp_path)["format_version"] == 2
    with pytest.raises(ArtifactVersionError, match="Recompile from the original logs"):
        load(tmp_path)


def test_unmatched_model_proposal_obeys_global_familiarity_floor():
    from stepdown.gate import ScoredPrediction, require_rule_familiarity

    score = ScoredPrediction("shipping", 0.999, True, 0.5, True)
    thresholds = Thresholds(0.9, 0.8, 0.99, 0.3)
    assert score.rejection(thresholds) is None
    gated = require_rule_familiarity(
        score, CodeTier({}, ()), "unmatched input", Thresholds(0.9, 0.8)
    )
    assert gated.rejection(thresholds) == "novel_input"


def test_embedding_expansion_plans_and_tests_at_same_cap(monkeypatch, tmp_path):
    from stepdown import compiler

    plan = compiler.candidate_sequence
    test = compiler.fixed_sequence
    budgets = {}

    def record_plan(*args, **kwargs):
        budgets["plan"] = args[2]
        return plan(*args, **kwargs) or (Thresholds(0.99, 0.5),)

    def record_test(*args, **kwargs):
        budgets["test"] = args[2]
        return test(*args, **kwargs)

    monkeypatch.setattr(compiler, "candidate_sequence", record_plan)
    monkeypatch.setattr(compiler, "fixed_sequence", record_test)
    policy = compile_step(
        "cap",
        rule_rows(5000),
        target_error=0.03,
        shadow_rate=0,
        _prepared_encoder=_NovelEncoder(tmp_path),
    )
    assert policy.report.code_enabled
    assert budgets["plan"] == 0.01
    assert budgets["test"] == budgets["plan"]
