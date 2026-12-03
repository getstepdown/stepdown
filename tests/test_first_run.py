"""Actionable diagnostics for the offline CLI."""

import hashlib
import json
import shlex
import sqlite3
import sys
from collections import namedtuple

import pytest

from stepdown.cli import main
from stepdown.doctor import diagnose


def _compile(path, tmp_path):
    return main(["compile", "--logs", str(path), "--name", "tickets", "--out", str(tmp_path)])


@pytest.mark.parametrize(
    ("payload", "fragment"),
    [
        (None, "Supply a Stepdown log path"),
        (b"", "Got 0 requests. Log at least 200"),
        (
            (b'{"input":"hi","output":"yes"}\n' + b'{"input":"bye","output":"no"}\n') * 25,
            "Got 50 requests. Log at least 200",
        ),
        (b'{"question":"secret","answer":"yes"}\n', "with string input and output fields"),
        (b"PK\x00\x00", "Use one JSON object per line"),
        (b"x" * 1_048_577, "Shorten or remove this row"),
        (b'{"input":"\xff","output":"secret"}', "Re-export the log as UTF-8 JSONL"),
    ],
    ids=["missing", "empty", "small", "fields", "binary", "oversize", "encoding"],
)
def test_compile_bad_inputs(tmp_path, capsys, payload, fragment):
    log = tmp_path / "rows.jsonl"
    if payload is not None:
        log.write_bytes(payload)
    with pytest.raises(SystemExit) as error:
        _compile(log, tmp_path)
    assert error.value.code == 2
    output = capsys.readouterr().err
    assert fragment in output
    assert "secret" not in output and "Traceback" not in output


def test_compile_accepts_windows_newlines(tmp_path):
    log = tmp_path / "rows.jsonl"
    log.write_bytes(
        b'\xef\xbb\xbf{"input":"hi","output":"yes"}\r\n'
        + b'{"input":"bye","output":"no"}\r\n' * 249
    )
    assert _compile(log, tmp_path) == 0


def test_compile_refuses_one_answer(tmp_path, capsys):
    log = tmp_path / "rows.jsonl"
    log.write_text('{"input":"hi","output":"yes"}\n' * 250)
    with pytest.raises(SystemExit) as error:
        _compile(log, tmp_path)
    assert error.value.code == 2
    assert "250 logged requests contain one distinct answer" in capsys.readouterr().err
    assert not (tmp_path / "tickets").exists()


def test_compile_reads_existing_sqlite_without_changing_schema(tmp_path, capsys):
    path = tmp_path / "origin.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE unrelated (data TEXT)")
    with pytest.raises(SystemExit):
        _compile(path, tmp_path)
    assert "not a usable SQLite log" in capsys.readouterr().err
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT name FROM sqlite_master").fetchall() == [("unrelated",)]


@pytest.mark.parametrize("command", ["inspect", "report"])
def test_commands_explain_missing_artifact(tmp_path, capsys, command):
    with pytest.raises(SystemExit):
        main([command, str(tmp_path / "missing")])
    assert "Cannot verify artifact" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("program", "timeout", "message"),
    [
        ("", "1", "nonempty fallback command"),
        ("pass", "0", "positive, finite --fallback-timeout"),
        ("import time; time.sleep(10)", "0.04", "fallback command timed out"),
        ("import sys; sys.exit(3)", "1", "exited with status 3"),
    ],
)
def test_eval_fallback_failures(rule_compiled, tmp_path, capsys, program, timeout, message):
    rule_compiled.save(tmp_path / "artifact")
    log = tmp_path / "eval.jsonl"
    log.write_text('{"input":"out of scope","output":"unknown"}\n')
    command = shlex.join((sys.executable, "-c", program)) if program else ""
    with pytest.raises(SystemExit):
        main(
            [
                "eval",
                str(tmp_path / "artifact"),
                "--data",
                str(log),
                "--fallback-cmd",
                command,
                "--fallback-timeout",
                timeout,
            ]
        )
    assert message in capsys.readouterr().err
    log.write_text("")
    with pytest.raises(SystemExit):
        main(["eval", str(tmp_path / "artifact"), "--data", str(log)])
    assert "evaluation log is empty" in capsys.readouterr().err


def test_doctor_reports_offline_checks(tmp_path, capsys, monkeypatch, model_compiled):
    monkeypatch.delenv("STEPDOWN_EMBEDDING_MODEL", raising=False)
    monkeypatch.setattr("stepdown.doctor.find_spec", lambda _: None)
    assert main(["doctor"]) == 0
    assert "Install stepdown[embed]" in capsys.readouterr().out
    encoder = tmp_path / "local"
    encoder.mkdir()
    (encoder / "model.onnx").write_bytes(b"fixture")
    monkeypatch.setattr(
        "stepdown.doctor._BGE_CHECKSUMS",
        {
            "model.onnx": hashlib.sha256(b"fixture").hexdigest(),
            "tokenizer.json": "expected",
        },
    )
    monkeypatch.setattr(
        "stepdown.doctor.shutil.disk_usage", lambda _: namedtuple("DiskUsage", ["free"])(free=0)
    )
    directory = tmp_path / "artifact"
    model_compiled.save(directory)
    checks = {item.name: item for item in diagnose(encoder, directory)}
    assert checks["model.onnx"].status == checks["artifact"].status == "ok"
    assert checks["disk"].status == "warning"
    assert checks["tokenizer.json"].status == "error"

    (encoder / "tokenizer.json").write_text("custom")
    manifest_file = directory / "manifest.json"
    manifest = json.loads(manifest_file.read_text())
    manifest["sklearn_version"] = "0.0"
    manifest_file.write_text(json.dumps(manifest))
    monkeypatch.setattr("stepdown.doctor.find_spec", lambda _: object())
    assert (
        main(["doctor", "--json", "--embedding-model", str(encoder), "--artifact", str(directory)])
        == 2
    )
    checks = {item["name"]: item for item in json.loads(capsys.readouterr().out)}
    assert checks["artifact"]["status"] == "error"
    assert checks["tokenizer.json"]["status"] == "warning"
