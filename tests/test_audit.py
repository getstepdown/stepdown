"""CLI and stable-report tests for the offline audit."""

import json
from datetime import datetime, timedelta
from hashlib import sha256
from html import unescape
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from stepdown import __version__
from stepdown.audit import AuditCosts, _sufficiency, write_audit
from stepdown.cli import main
from stepdown.importers import load_logs


def _log(path, *, steps=False):
    rows = []
    for i in range(480):
        answer = "refund" if i % 2 else "shipping"
        row = {"input": f"customer@example.com {answer}", "output": answer}
        if steps:
            row["step_id"] = "task-a" if i % 3 else "task-b"
        rows.append(json.dumps(row))
    path.write_text("\n".join(rows))
    return path


def test_audit_cli_and_golden_json(tmp_path, monkeypatch):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    logfile = _log(tmp_path / "fixture.jsonl")
    result = tmp_path / "audit"
    assert (
        main(
            [
                "audit",
                str(logfile),
                "--redact",
                "email",
                "--target-error",
                "0.1",
                "--monthly-calls",
                "2000000",
                "--teacher-cost-per-call",
                "0.004",
                "--out",
                str(result),
            ]
        )
        == 0
    )
    summary = json.loads((result / "report.json").read_text())
    assert summary.pop("stepdown_version") == __version__
    provenance = summary["provenance"]
    assert datetime.fromisoformat(provenance.pop("created_at")).utcoffset() == timedelta()
    assert len(bytes.fromhex(provenance.pop("core_source_sha256"))) == 32
    assert provenance["input_sha256"] == sha256(logfile.read_bytes()).hexdigest()
    golden = Path(__file__).parent / "fixtures" / "audit_v2.json"
    assert summary == json.loads(golden.read_text())
    assert (result / "compiled-eps-0.1" / "manifest.json").exists()
    consistency = (result / "report.md").read_text().split("### Teacher consistency", 1)[1]
    assert consistency.strip().startswith("- Near-duplicate inputs")
    assert "480 of 480 rows (100.00%) had normalized repeats" in consistency
    for path in ("report.json", "report.md"):
        text = (result / path).read_text()
        assert "customer@example.com" not in text
        assert "refund" not in text


def test_multi_step_small_audit_and_example_redaction(tmp_path, monkeypatch):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    source = _log(tmp_path / "fixture.jsonl", steps=True)
    out = tmp_path / "report"
    logs = load_logs(source)
    result = write_audit(
        logs,
        source=source,
        out=out,
        errors=[0.1],
        costs=AuditCosts(100, 0.004),
        show_examples=True,
    )
    assert len(result["steps"]) == 2
    assert "[EMAIL]" in unescape((out / "report.md").read_text())
    assert "customer@example.com" not in (out / "report.json").read_text()
    with pytest.raises(FileExistsError, match="not empty"):
        write_audit(logs, source=source, out=out, errors=[0.1], costs=AuditCosts(1, 0))


def test_cli_step_key_dates_labels_and_import_warnings(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    source = tmp_path / "provider.jsonl"
    out = tmp_path / "report"
    source.write_text(
        "\n".join(
            json.dumps(
                {
                    "step": "support",
                    "messages": [
                        {"role": "system", "content": f"Classify this. User ID {i}"},
                        {"role": "user", "content": "Refund"},
                    ],
                    "response": {
                        "model": f"private-model-{i}",
                        "choices": [{"message": {"content": "billing@example.com | <label>"}}],
                        "created": 1_782_000_000 + i * 86400,
                    },
                }
            )
            for i in range(2)
        )
    )
    assert (
        main(
            [
                "audit",
                str(source),
                "--step-key",
                "step",
                "--out",
                str(out),
                "--monthly-calls",
                "10",
                "--teacher-cost-per-call",
                "0.01",
                "--show-labels",
            ]
        )
        == 0
    )
    assert "Imported 1 groups from 2 rows" in capsys.readouterr().err
    result = (out / "report.json").read_text()
    assert "private-model" not in result
    parsed = json.loads(result)
    assert parsed["import"]["group_size_distribution"] == {"2": 1}
    assert any("2 teacher models" in warning for warning in parsed["import"]["warnings"])
    assert parsed["steps"][0]["profile"]["teachers"] == [
        {"teacher_id": "teacher-1", "count": 1},
        {"teacher_id": "teacher-2", "count": 1},
    ]
    profile = parsed["steps"][0]["profile"]
    assert "examples" not in profile
    assert profile["date_range"] == {"start": "2026-06-21", "end": "2026-06-22"}
    assert profile["labels"][0]["name"] == "[EMAIL] | <label>"
    assert "&#91;EMAIL&#93; &#124; &lt;label&gt;" in (out / "report.md").read_text()


def test_sufficiency_only_shows_floors_when_no_run_certifies():
    def point(rows, high):
        return {"rows": rows, "coverage": {"high": high}}

    curve = [point(2500, 0), point(5000, 0), point(10000, 0.514)]
    sufficiency = _sufficiency(curve, 0.01)
    assert sufficiency["status"] == "coverage_observed"
    assert "between 5,000 and 10,000" in sufficiency["statement"]
    assert "best_case_logged_rows" not in sufficiency
    empty = _sufficiency([*curve[:-1], point(10000, 0)], 0.01)
    assert empty["status"] == "no_coverage"
    floors = empty["best_case_logged_rows"]
    assert floors["exact_only"] < floors["model_only"] < floors["model_with_code_screened_in"]
    assert _sufficiency([point(2500, 0.1), *curve[1:2]], 0.01)["status"] == "inconsistent"


@given(
    monthly=st.integers(min_value=0, max_value=1_000_000_000),
    teacher=st.floats(min_value=0, max_value=1),
    coverage=st.floats(min_value=0, max_value=1),
    shadow=st.floats(min_value=0, max_value=1),
)
def test_cost_monotonicity(monthly, teacher, coverage, shadow):
    costs = AuditCosts(monthly, teacher, shadow)
    assert costs.savings(coverage) >= costs.savings(coverage / 2)
    assert AuditCosts(monthly, teacher, shadow, 0.05).savings(coverage) <= costs.savings(coverage)


def test_audit_explains_suppressed_ceiling(tmp_path, monkeypatch):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    path = tmp_path / "sparse.jsonl"
    path.write_text(
        "\n".join(
            json.dumps({"input": "repeat" if index < 2 else f"input {index}", "output": "a"})
            for index in range(21)
        )
    )
    out = tmp_path / "audit"
    write_audit(load_logs(path), source=path, out=out, errors=[0.01, 0.03], costs=AuditCosts(10, 0))
    report = (out / "report.md").read_text()
    assert "not enough repeats to estimate" in report
    assert "2 of 21 rows (9.52%) had normalized repeats" in report
    assert "coverage ceiling of 100.00%" not in report
