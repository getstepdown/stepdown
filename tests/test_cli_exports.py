"""The compile, why, eval and audit commands read the same exports."""

import csv
import json
import random

import pytest

import stepdown as sd
from stepdown.artifact import load
from stepdown.cli import main
from stepdown.diagnosis import label_warnings
from stepdown.importers import load_logs
from stepdown.probabilities import KEY

WORDS = {
    "billing": ["refund", "invoice", "charge", "payment"],
    "shipping": ["package", "tracking", "delivery", "courier"],
}


@pytest.fixture(scope="module")
def rows():
    draw = random.Random(0)
    result = []
    for i in range(900):
        label = draw.choice(sorted(WORDS))
        result.append((f"{draw.choice(WORDS[label])} {draw.choice(WORDS[label])} {i}", label))
    return result


def _chat(text, label, system="Classify the request."):
    return {
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": text},
            {"role": "assistant", "content": label},
        ]
    }


def _write(path, rows):
    if path.suffix == ".csv":
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    elif path.suffix == ".json":
        path.write_text(json.dumps(rows), encoding="utf-8")
    else:
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    return path


def _compile(path, out, *options):
    base = ["compile", "--logs", str(path), "--name", "t", "--target-error", "0.03"]
    return main([*base, "--out", str(out), *options])


@pytest.mark.parametrize(
    ("name", "build"),
    [
        ("native.jsonl", lambda text, label: {"input": text, "output": label}),
        ("chat.jsonl", _chat),
        ("table.csv", lambda text, label: {"text": text, "label": label}),
        ("array.json", lambda text, label: {"prompt": text, "completion": label}),
    ],
)
def test_every_export_compiles_to_the_same_step(tmp_path, capsys, rows, name, build):
    log = _write(tmp_path / name, [build(*row) for row in rows])
    assert _compile(log, tmp_path / "out") == 0
    out, err = capsys.readouterr()
    assert out.strip() == str(tmp_path / "out" / "t")  # stdout stays a bare path for scripts
    assert "of requests like these are answered locally" in err
    step = load(tmp_path / "out" / "t", fallback=lambda text: "llm")
    assert step.report.records == len(rows)
    assert step.route("refund payment 5000").answer == "billing"
    assert main(["why", str(log), "--target-error", "0.03"]) == 0
    assert main(["eval", str(tmp_path / "out" / "t"), "--data", str(log)]) == 0


def test_named_fields_are_reported_and_ambiguity_is_refused(tmp_path, capsys, rows):
    log = _write(
        tmp_path / "a.csv", [{"text": x, "label": y, "id": i} for i, (x, y) in enumerate(rows)]
    )
    assert "'text'" in load_logs(log).warnings[0] and "'label'" in load_logs(log).warnings[0]
    both = [{"text": x, "label": y, "category": y} for x, y in rows]
    with pytest.raises(SystemExit):
        _compile(_write(tmp_path / "b.csv", both), tmp_path / "out")
    assert "Fields in this row: text, label, category" in capsys.readouterr().err
    options = ("--input-field", "text", "--output-field", "category")
    assert _compile(tmp_path / "b.csv", tmp_path / "out", *options) == 0


def test_several_tasks_need_a_choice(tmp_path, capsys, rows):
    log = [_chat(*row, system="Route the ticket.") for row in rows]
    log += [_chat(text, label.upper(), system="Pick a team.") for text, label in rows]
    path = _write(tmp_path / "two.jsonl", log)
    with pytest.raises(SystemExit):
        _compile(path, tmp_path / "out")
    assert "The export holds 2 tasks" in capsys.readouterr().err
    task = next(key for key, group in load_logs(path).groups.items() if group[0].output.isupper())
    assert _compile(path, tmp_path / "out", "--task", task) == 0
    assert set(load(tmp_path / "out" / "t", fallback=str).report.label_counts) == {
        "BILLING",
        "SHIPPING",
    }
    with pytest.raises(SystemExit):
        _compile(path, tmp_path / "out2", "--task", "nope")
    assert "No task 'nope'" in capsys.readouterr().err


def test_lenient_skips_and_counts_bad_rows(tmp_path, capsys, rows):
    log = tmp_path / "rows.jsonl"
    good = [json.dumps({"input": x, "output": y}) for x, y in rows]
    log.write_text("\n".join([*good, "{broken", json.dumps({"input": "x", "output": None})]))
    with pytest.raises(SystemExit):
        _compile(log, tmp_path / "out")
    assert f"line {len(rows) + 1}" in capsys.readouterr().err
    assert _compile(log, tmp_path / "out", "--lenient") == 0
    assert "Skipped 2 rows: invalid json 1, empty output 1." in capsys.readouterr().err


def test_nothing_certified_points_to_why(tmp_path, capsys):
    draw = random.Random(1)
    noise = [{"input": f"note {i}", "output": draw.choice("ab")} for i in range(400)]
    assert _compile(_write(tmp_path / "noise.jsonl", noise), tmp_path / "out") == 0
    assert "Nothing was certified" in (err := capsys.readouterr().err) and "stepdown why" in err


def test_label_warnings():
    assert label_warnings({"billing": 50, "shipping": 50}) == []
    (variants,) = label_warnings({"billing": 50, "Billing ": 50, "shipping": 5})
    assert "1 label is logged in several spellings" in variants and "'Billing '" in variants
    (text,) = label_warnings({f"because {i}": 1 for i in range(10)})
    assert "looks like free text" in text


def test_imports_keep_label_probabilities_unless_labels_are_renamed(tmp_path, rows):
    log = [
        {"input": x, "output": y, "meta": {KEY: {y: 0.9}}, "ts": "", "teacher": None}
        for x, y in rows
    ]
    path = _write(tmp_path / "p.jsonl", log)
    (kept,) = load_logs(path).groups.values()
    assert all(KEY in row.meta for row in kept)
    (renamed,) = load_logs(path, label_map={"billing": "money"}).groups.values()
    assert {row.output for row in renamed if KEY in row.meta} == {"shipping"}


def test_audit_without_prices(tmp_path, capsys, monkeypatch, rows):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    log = _write(tmp_path / "a.jsonl", [{"input": x, "output": y} for x, y in rows])
    base = ["audit", str(log), "--target-error", "0.03", "--out", str(tmp_path / "audit")]
    with pytest.raises(SystemExit):
        main([*base, "--monthly-calls", "10"])
    assert "or neither" in capsys.readouterr().err
    assert main(base) == 0
    report = json.loads((tmp_path / "audit" / "report.json").read_text())
    assert report["cost_model"] is None
    assert report["steps"][0]["budgets"][0]["monthly_savings_usd"] is None
    text = (tmp_path / "audit" / "report.md").read_text()
    assert "Savings are not estimated" in text and "USD" not in text


def test_version(capsys):
    with pytest.raises(SystemExit) as stop:
        main(["--version"])
    assert stop.value.code == 0
    assert capsys.readouterr().out == f"stepdown {sd.__version__}\n"
