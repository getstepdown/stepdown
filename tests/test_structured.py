"""Finite outputs and validation of the all-fields certification event."""

import json
from random import Random

import pytest

from stepdown import Abstain, ArtifactVersionError, Record, compile_step, evaluate, load
from stepdown.structured import OutputSchema, _certify

SCHEMA = {
    "type": "object",
    "properties": {"intent": {"enum": ["refund", "shipping"]}, "needs_human": {"type": "boolean"}},
    "additionalProperties": False,
}
ANSWERS = [
    ("refund please", '{"needs_human": true, "intent": "refund"}'),
    ("where package", '{"intent": "shipping", "needs_human": false}'),
]


@pytest.mark.parametrize("certification", ["joint", "per-field"])
def test_compiled_object_and_fallback_round_trip(tmp_path, certification):
    requests = [Record(*ANSWERS[index % 2]) for index in range(1800)]
    table = compile_step(
        "tickets",
        requests,
        fallback=lambda _: "fallback",
        shadow_rate=1,
        output_schema=SCHEMA,
        target_error=0.03,
        certification=certification,
    )
    assert table.report.coverage == 1
    result = table.route(ANSWERS[0][0])
    assert result.shadowed
    assert json.loads(result.answer) == json.loads(ANSWERS[0][1])
    assert table.route("unseen statement").answer == "fallback"
    assert [route.answer for route in table.route_batch([ANSWERS[0][0], "new"])] == [
        result.answer,
        "fallback",
    ]
    assert evaluate(table, ANSWERS, 0).cheap_path_disagreement == 0
    target = tmp_path / "compiled"
    table.save(target)
    with pytest.raises(ArtifactVersionError, match="Load the parent"):
        load(target / "field-0")
    assert all(
        field.report.train_records == len(requests) - table.report.certification_records
        for field in table._fields.values()
    )
    assert all(field.report.certification_records == 0 for field in table._fields.values())
    restored = load(target)
    assert restored.report == table.report
    assert restored(ANSWERS[1][0]) == table(ANSWERS[1][0])
    with pytest.raises(Abstain, match="structured_field_abstained"):
        restored.route("unseen statement")
    (target / "field-0" / "manifest.json").write_text("{}")
    with pytest.raises(ArtifactVersionError, match="checksum mismatch"):
        load(target)


def test_multilabel_is_canonical_and_rejects_unseen_tags():
    schema = {"type": "array", "items": {"enum": ["late", "priority", "unknown"]}}
    pairs = [("package request", '["priority", "late"]'), ("refund request", "[]")]
    records = pairs * 900
    policy = compile_step("tags", records, output_schema=schema, target_error=0.03)
    assert policy("package request") == '["late","priority"]'
    assert evaluate(policy, pairs, 0).cheap_path_disagreement == 0
    with pytest.raises(Abstain):
        policy.route("novel subject")
    with pytest.raises(ValueError, match="row 1"):
        compile_step("tags", [("new", '["unlisted"]')], output_schema=schema)
    with pytest.raises(ValueError, match="joint certification"):
        compile_step("tags", records, output_schema=schema, certification="per-field")


def test_per_field_certification_checks_the_same_acceptance_event():
    schema = OutputSchema.parse(SCHEMA)
    accepted = schema.labels(ANSWERS[0][1])
    wrong = {**accepted, "needs_human": "false"}
    holdout = [(None, accepted)] * 500 + [(accepted, wrong)] * 100
    joint, fields, upper = _certify(
        schema, holdout, 0.03, 0.05, {"intent": 0.05, "needs_human": 0.05}
    )
    assert joint.accepted == fields["intent"].accepted == fields["needs_human"].accepted == 100
    assert joint.errors == fields["needs_human"].errors == 100
    assert upper is None


def test_finite_catalog_of_over_a_thousand_values():
    vocabulary = [f"sku-{index}" for index in range(1001)]
    rng = Random(9)
    rows = [
        (f"catalog code {index}", vocabulary[index]) for index in rng.choices(range(1000), k=16_000)
    ]
    schema = {"type": "string", "enum": vocabulary}
    compiled = compile_step("catalog", rows, output_schema=schema, small_data="exact_first")
    assert compiled.report.coverage >= 0.99
    assert compiled("catalog code 400") == "sku-400"
    with pytest.raises(Abstain):
        compiled("catalog code 1000")
    with pytest.raises(ValueError, match="outside the declared"):
        compile_step("catalog", [("input", "other")], output_schema=schema)


@pytest.mark.parametrize(
    "schema",
    [
        {"type": "object", "properties": {"description": {"type": "string"}}},
        {"type": "object", "properties": {"a": {"enum": []}}},
        {"type": "object", "properties": {"a": {"enum": ["same", "same"]}}},
        {"type": "object", "properties": {"a": {"type": "boolean"}}, "required": []},
        {"type": "object", "properties": {"a": {"type": "boolean"}}, "additionalProperties": True},
        {"type": "array", "items": {"type": "string"}},
        {"type": "array", "items": {"enum": ["a"]}, "uniqueItems": False},
        {"type": "string"},
    ],
)
def test_reject_unsupported_fields(schema):
    with pytest.raises(ValueError):
        OutputSchema.parse(schema)


@pytest.mark.parametrize("kind", ["joint", "per-field", "tag-set"])
def test_structured_false_certification_on_200_seeds(kind):
    if kind == "tag-set":
        schema = OutputSchema.parse({"type": "array", "items": {"enum": ["a", "b"]}})
        first, second = {"a": "true", "b": "true"}, {"a": "false", "b": "true"}
    else:
        schema = OutputSchema.parse(SCHEMA)
        first = schema.labels(ANSWERS[0][1])
        second = {**first, "needs_human": "false"}
    budgets = {"intent": 0.05, "needs_human": 0.05} if kind == "per-field" else None
    violations = 0
    for seed in range(200):
        rng = Random(seed)
        rows = [
            (first if rng.random() < 0.8 else None, second if rng.random() < 0.0501 else first)
            for _ in range(600)
        ]
        cert = _certify(schema, rows, 0.05, 0.05, budgets)
        violations += cert[2] is not None
    assert violations / 200 <= 0.075


def test_one_canonical_object_answer_is_refused():
    from stepdown import NotEnoughData

    rows = [
        ("same", '{"intent":"refund","needs_human":true}'),
        ("same", '{"needs_human":true, "intent":"refund"}'),
    ] * 200
    with pytest.raises(NotEnoughData, match="one distinct answer"):
        compile_step("constant", rows, output_schema=SCHEMA)


def test_structured_warns_on_unobserved_schema_values():
    schema = {
        **SCHEMA,
        "properties": {
            "intent": {"enum": ["refund", "shipping", "missing"]},
            "needs_human": {"type": "boolean"},
        },
    }
    policy = compile_step("enum", ANSWERS * 900, output_schema=schema, target_error=0.03)
    assert (
        "Field 'intent' has 1 declared values with zero logged requests." in policy.report.warnings
    )
