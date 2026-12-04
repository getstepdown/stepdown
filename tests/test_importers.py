"""Handwritten log fixtures for the supported export shapes."""

import csv
import json
import sys
from uuid import UUID

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from stepdown import Record
from stepdown.importers import load_logs
from stepdown.importers.redact import make_redactor

USER = {"role": "user", "content": "Need a refund"}
CHOICE = {"message": {"role": "assistant", "content": "refund"}, "finish_reason": "stop"}
ANTHROPIC = {
    "request": {"system": "Classify", "messages": [USER]},
    "response": {"stop_reason": "end_turn", "content": [{"type": "text", "text": "refund"}]},
}
OTEL = {
    "gen_ai.input.messages": [
        {"role": "user", "parts": [{"type": "text", "content": "Need a refund"}]}
    ],
    "gen_ai.output.messages": [
        {"role": "assistant", "parts": [{"type": "text", "content": "refund"}]}
    ],
}


@pytest.mark.parametrize(
    ("row", "format"),
    [
        ({"input": "Need a refund", "output": "refund", "ts": "2026-11-24"}, "native"),
        ({"messages": [USER], "choices": [CHOICE]}, "openai"),
        ({"request": {"messages": [USER]}, "response": {"choices": [CHOICE]}}, "openai"),
        (ANTHROPIC, "anthropic"),
        (
            {
                "trace_id": "x",
                "type": "GENERATION",
                "input": json.dumps([USER]),
                "output": "refund",
                "prompt_name": "support",
                "prompt_version": 2,
            },
            "langfuse",
        ),
        (
            {
                "name": "classify",
                "run_type": "llm",
                "inputs": {"messages": [USER]},
                "outputs": {"content": "refund"},
            },
            "langsmith",
        ),
        ({"attributes": OTEL}, "otel"),
    ],
)
def test_handwritten_export(tmp_path, row, format):
    file = tmp_path / "sample.jsonl"
    file.write_text(json.dumps(row) + "\n")
    batch = load_logs(file)
    assert batch.format == format
    (records,) = batch.groups.values()
    assert [(record.input, record.output) for record in records] == [("Need a refund", "refund")]


def test_otlp_envelope_and_serialized_attributes(tmp_path):
    attrs = [
        {"key": key, "value": {"stringValue": json.dumps(value)}} for key, value in OTEL.items()
    ]
    file = tmp_path / "trace.json"
    file.write_text(
        json.dumps({"resourceSpans": [{"scopeSpans": [{"spans": [{"attributes": attrs}]}]}]})
    )
    assert load_logs(file).format == "otel"


def test_csv_field_paths_and_windows_line_endings(tmp_path):
    file = tmp_path / "rows.csv"
    with file.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["request", "category"])
        writer.writerow([json.dumps({"messages": [{"content": "other"}, USER]}), " BILLING "])
    batch = load_logs(
        file,
        input_field="request.messages[-1].content",
        output_field="category",
        case_insensitive=True,
        label_map={"BILLING": "refund"},
    )
    assert batch.groups["default"][0].input == "Need a refund"
    assert batch.groups["default"][0].output == "refund"


def test_groups_prompts_and_counts_collapsed_labels(tmp_path):
    file = tmp_path / "rows.jsonl"
    file.write_text(
        "\n".join(
            json.dumps(
                {
                    "messages": [{"role": "system", "content": prompt}, USER],
                    "response": output,
                }
            )
            for prompt, output in [
                ("billing", " REFUND "),
                ("billing", '{"label":"refund"}'),
                ("security", "refund"),
            ]
        )
    )
    batch = load_logs(file, case_insensitive=True)
    assert sorted(len(v) for v in batch.groups.values()) == [1, 2]
    assert sorted(item["refund"] for item in batch.label_variants.values()) == [1, 2]


def test_grouping_masks_request_values_and_warns_on_fragmentation(tmp_path):
    file = tmp_path / "jobs.jsonl"
    rows = []
    for i in range(200):
        prompt = (
            f"Classify support tickets. Today is 2026-11-{i % 30 + 1:02d}; "
            f"user id {i}; session {UUID(int=i)}; visitor{i}@example.com; "
            f"customer name: Customer {i}; account {900000 + i}."
        )
        rows.append(
            {
                "metadata": {"task": "support"},
                "messages": [{"role": "system", "content": prompt}, USER],
                "response": {"model": "model-a" if i < 150 else "model-b", "choices": [CHOICE]},
            }
        )
    file.write_text("\n".join(map(json.dumps, rows)))
    batch = load_logs(file)
    assert batch.group_size_distribution == {200: 1}
    assert list(batch.teacher_counts.values()) == [{"model-a": 150, "model-b": 50}]
    assert any("multiple raw system prompts" in note for note in batch.warnings)
    assert any("2 teacher models" in note for note in batch.warnings)

    exact = load_logs(file, exact_system_prompt=True)
    assert exact.group_size_distribution == {1: 200}
    assert any("10% group-count threshold" in note for note in exact.warnings)
    assert any("below the 200-row compile minimum" in note for note in exact.warnings)

    rows[0]["metadata"]["task"] = "security"
    file.write_text("\n".join(map(json.dumps, rows)))
    separate = load_logs(file, step_key="metadata.task")
    assert separate.group_size_distribution == {1: 1, 199: 1}
    ignored = load_logs(file, ignore_system_prompt=True)
    assert list(ignored.groups) == ["default"]


def test_prompt_template_preserves_numeric_policy_and_masks_named_request_values(tmp_path):
    file = tmp_path / "tasks.jsonl"
    rows = []
    for date, request_id, maximum in (
        ("November 24, 2026", "request_001", 3),
        ("January 10, 2027", "request_002", 3),
        ("January 11, 2027", "request_003", 5),
    ):
        rows.append(
            {
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            f"Return a rating from 1 to {maximum}. "
                            f"Today is {date}; user_id={request_id}."
                        ),
                    },
                    USER,
                ],
                "response": {"choices": [CHOICE]},
            }
        )
    file.write_text("\n".join(map(json.dumps, rows)))
    assert load_logs(file).group_size_distribution == {1: 1, 2: 1}


def test_prompt_versions_are_distinct_and_cache_metadata_is_ignored(tmp_path):
    file = tmp_path / "observations.jsonl"
    file.write_text(
        "\n".join(
            json.dumps(
                {
                    "trace_id": str(version),
                    "input": "a",
                    "output": "b",
                    "prompt_name": "billing",
                    "prompt_version": version,
                }
            )
            for version in (1, 2)
        )
    )
    assert len(load_logs(file, ignore_system_prompt=True).groups) == 2
    file.write_text(
        "\n".join(
            json.dumps(
                {
                    **ANTHROPIC,
                    "request": {
                        "messages": [USER],
                        "system": [{"type": "text", "text": "Billing", **extra}],
                    },
                }
            )
            for extra in ({}, {"cache_control": {"type": "ephemeral"}})
        )
    )
    assert load_logs(file).group_size_distribution == {2: 1}


@pytest.mark.parametrize(
    ("raw", "label"),
    [
        (True, "true"),
        (1, "1"),
        (0.25, "0.25"),
        ({"label": "refund", "confidence": 0.9}, "refund"),
        ('{"label":"refund","reasoning":"evidence"}', "refund"),
    ],
)
def test_scalar_and_label_wrapper(tmp_path, raw, label):
    file = tmp_path / "scalar.jsonl"
    file.write_text(json.dumps({"input": "Request", "output": raw}))
    assert load_logs(file).groups["default"][0].output == label


def test_csv_large_fields_and_loud_truncation(tmp_path):
    file = tmp_path / "rows.csv"
    file.write_text("input,output\nstart,a\n" + "x" * 200_000 + ",b\nend,c\n")
    before = csv.field_size_limit()
    batch = load_logs(file, strict=False)
    assert batch.rows_read == 3 and batch.dropped == {}
    assert csv.field_size_limit() == before
    file.write_text("input,output\nstart,a\n" + "x" * 1_048_577 + ",b\nend,c\n")
    with pytest.raises(ValueError, match="invalid csv truncated"):
        load_logs(file)
    batch = load_logs(file, strict=False)
    assert batch.truncated_after_row == 1
    assert batch.dropped == {"invalid_csv_truncated": 1}
    assert "truncated after row 1" in batch.warnings[0]


def test_empty_export_has_actionable_error(tmp_path):
    file = tmp_path / "empty.csv"
    file.touch()
    with pytest.raises(ValueError, match="export file is empty"):
        load_logs(file)


@pytest.mark.parametrize(
    "text",
    [
        "Order placed 2026-11-24 10:30",
        "refund of 1 250 000.00 EUR",
        "invoice INV 2026 0001 2345",
        "refund of USD 1234567890",
        "refund of 1234567890 EUR",
    ],
)
def test_phone_redactor_preserves_dates_invoices_and_amounts(text):
    assert make_redactor(("phone",))(text) == text


@pytest.mark.parametrize("text", ["(202) 555-0101", "202.555.0101", "+44 20 7946 0958"])
def test_phone_redactor_preserves_surrounding_text(text):
    assert make_redactor(("phone",))(f"Call {text} tomorrow") == "Call [PHONE] tomorrow"


def test_lenient_counts_and_strict_errors(tmp_path):
    file = tmp_path / "rows.jsonl"
    file.write_bytes(b'{"input":"question","output":"answer"}\n\xff\n{broken\n{}\n')
    with pytest.raises(ValueError, match="invalid utf8"):
        load_logs(file)
    batch = load_logs(file, strict=False)
    assert batch.rows_read == 4
    assert batch.dropped == {"invalid_utf8": 1, "invalid_json": 1, "missing_field": 1}


def test_refusals_truncation_and_tools_are_counted(tmp_path):
    file = tmp_path / "anthropic.jsonl"
    rows = [ANTHROPIC] + [
        {**ANTHROPIC, "response": {"stop_reason": reason, "content": [{"type": "tool_use"}]}}
        for reason in ["refusal", "max_tokens", "tool_use"]
    ]
    file.write_text("\n".join(json.dumps(r) for r in rows))
    assert load_logs(file, strict=False).dropped == {"refusal": 1, "max_tokens": 1, "tool_use": 1}


def test_redactors_and_free_text_privacy(tmp_path):
    redact = make_redactor(("iban", "card", "email", "phone"))
    protected = [
        ("GB82 WEST 1234 5698 7654 32", "IBAN"),
        ("4111 1111 1111 1111", "CARD"),
        ("mail@example.com", "EMAIL"),
        ("+1 202-555-0101", "PHONE"),
    ]
    for value, kind in protected:
        assert redact(value) == f"[{kind}]"
    file = tmp_path / "rows.jsonl"
    file.write_text(json.dumps({"input": "mail@example.com", "output": "refund"}))
    assert (
        load_logs(file, redactors=("email",), redact=str.lower).groups["default"][0].input
        == "[email]"
    )
    file.write_text(json.dumps({"input": "a", "output": "Sensitive report " * 12}))
    with pytest.raises(ValueError, match="small set of labels") as caught:
        load_logs(file)
    assert "Sensitive report" not in str(caught.value)


@pytest.mark.parametrize("extension", ["jsonl", "csv"])
@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(payload=st.binary(max_size=200))
def test_malformed_exports_fail_cleanly(tmp_path, extension, payload):
    file = tmp_path / f"generated.{extension}"
    file.write_bytes(payload)
    try:
        load_logs(file, strict=False)
    except ValueError:
        pass


@settings(max_examples=50, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    pairs=st.lists(
        st.tuples(
            st.text(min_size=1, max_size=90).filter(
                # Python 3.10's CSV writer cannot write embedded NULs.
                lambda text: (
                    bool(text.strip()) and (sys.version_info >= (3, 11) or "\0" not in text)
                )
            ),
            st.sampled_from(("refund", "shipping", "customer")),
        ),
        min_size=1,
        max_size=8,
    )
)
def test_native_and_csv_round_trip(tmp_path, pairs):
    native = tmp_path / "roundtrip.jsonl"
    native.write_text("\n".join(Record(text, label).to_json() for text, label in pairs))
    csv_path = tmp_path / "roundtrip.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("input", "output"))
        writer.writerows(pairs)
    for path in (native, csv_path):
        assert [(row.input, row.output) for row in load_logs(path).groups["default"]] == pairs
