"""Trusted artifact round trips, version checks, and CLI behavior."""

import hashlib
import json
import subprocess
import sys

import joblib
import numpy as np
import pytest
from conftest import model_rows, rule_rows

from stepdown import (
    ArtifactVersionError,
    JsonlStore,
    Record,
    compile_step,
    load,
    sign_artifact,
)
from stepdown.artifact import read_manifest
from stepdown.cli import main
from stepdown.normalize import normalize


def test_standalone_generated_rules(rule_compiled, tmp_path):
    directory = tmp_path / "artifact"
    directory.mkdir()
    rule_compiled.save(directory)
    exact = next(iter(rule_compiled._code.exact))
    queries = ["ＴRACK—MY PACKAGE: 781568", "request a refund 789", "hello", exact]
    source = (
        "import importlib.util, json, sys;"
        "assert importlib.util.find_spec('stepdown') is None;"
        "spec = importlib.util.spec_from_file_location('rules', sys.argv[1]);"
        "rules = importlib.util.module_from_spec(spec);"
        "spec.loader.exec_module(rules);"
        "print(json.dumps([rules.run(x) for x in json.loads(sys.argv[2])]))"
    )
    run = subprocess.run(
        [
            sys.executable,
            "-I",
            "-S",
            "-c",
            source,
            str(directory / "rules.py"),
            json.dumps(queries),
        ],
        text=True,
        capture_output=True,
        check=True,
        cwd=tmp_path,
    )
    # Standalone code has no novelty reference. Only exact hits may answer.
    expected = [rule_compiled._code.exact.get(normalize(text)) for text in queries]
    assert json.loads(run.stdout) == expected
    restored = load(directory)
    assert restored.report == rule_compiled.report
    assert restored.route(exact).code_path == "exact"
    assert restored._cheap(normalize(queries[0])) == rule_compiled._cheap(normalize(queries[0]))
    assert restored._rule_thresholds == rule_compiled._rule_thresholds
    assert read_manifest(directory)["format_version"] == 5
    manifest_path = directory / "manifest.json"
    legacy = json.loads(manifest_path.read_text())
    del legacy["report"]["certification_unit"]
    manifest_path.write_text(json.dumps(legacy))
    old_report = load(directory).report
    assert old_report.certification_unit == "normalized_input"
    assert "each group equal weight" in old_report.to_markdown()
    with pytest.raises(FileExistsError):
        rule_compiled.save(directory)


def test_model_roundtrip_and_version_compatibility(model_compiled, tmp_path):
    directory = tmp_path / "artifact"
    model_compiled.save(directory)
    restored = load(directory, fallback=lambda _: "fallback")
    text = "please refund refund refund case99999"
    first, second = model_compiled.route(text), restored.route(text)
    assert first.answer == second.answer
    assert first.tier == second.tier == "model"
    assert first.confidence == second.confidence
    assert first.novelty_p == second.novelty_p
    assert restored("other tokens") == "fallback"
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    assert set(manifest["sha256"]) == {
        "rules.py",
        "model.json",
        "model.npz",
        "novelty.npz",
        "REPORT.md",
    }
    assert len(manifest["data_hash"]) == 64
    manifest["sklearn_version"] = "incompatible"
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ArtifactVersionError, match="scikit-learn"):
        load(directory)


@pytest.mark.parametrize("field", ["format_version", "normalization_version", "unicode_version"])
def test_reject_bad_format_and_normalization(rule_compiled, tmp_path, field):
    rule_compiled.save(tmp_path)
    manifest_path = tmp_path / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest[field] = 999
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ArtifactVersionError, match=field):
        load(tmp_path)


def test_reject_checksum_mismatch_before_deserializing(model_compiled, tmp_path, monkeypatch):
    model_compiled.save(tmp_path)
    (tmp_path / "model.npz").write_bytes(b"corrupt")
    monkeypatch.setattr("stepdown.artifact.joblib.load", lambda _: pytest.fail("not verified"))
    with pytest.raises(ArtifactVersionError, match="checksum mismatch"):
        load(tmp_path)


def test_invalid_artifact_structure(rule_compiled, tmp_path):
    with pytest.raises(ArtifactVersionError, match="Cannot verify"):
        load(tmp_path)
    rule_compiled.save(tmp_path)
    manifest_path = tmp_path / "manifest.json"
    original = json.loads(manifest_path.read_text())
    for bad_contents, message in [
        ([], "JSON object"),
        ({**original, "sha256": {}}, "checksums"),
        ({**original, "disabled_tiers": ["invalid"]}, "disabled tier"),
        ({**original, "report": {}}, "Cannot load artifact"),
    ]:
        manifest_path.write_text(json.dumps(bad_contents))
        with pytest.raises(ArtifactVersionError, match=message):
            load(tmp_path)


def test_reject_model_payload_with_wrong_type(model_compiled, tmp_path):
    model_compiled.save(tmp_path)
    model_path = tmp_path / "model.json"
    model_path.write_text('{"enabled": false}')
    manifest = read_manifest_with_updated_file(tmp_path, model_path)
    assert manifest["thresholds"] is not None
    with pytest.raises(ArtifactVersionError, match="model or novelty reference"):
        load(tmp_path)


def test_format_one_requires_explicit_legacy_opt_in(model_compiled, tmp_path, monkeypatch):
    model_compiled.save(tmp_path)
    model_file = tmp_path / "model.joblib"
    joblib.dump(model_compiled._model, model_file)
    manifest = read_manifest_with_updated_file(tmp_path, model_file)
    manifest["format_version"] = 1
    del manifest["sha256"]["model.json"], manifest["sha256"]["model.npz"]
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    assert read_manifest(tmp_path)["format_version"] == 1
    with monkeypatch.context() as guard:
        guard.setattr("stepdown.artifact.joblib.load", lambda _: pytest.fail("legacy load"))
        with pytest.raises(ArtifactVersionError, match="legacy_joblib=True"):
            load(tmp_path)
    with pytest.warns(FutureWarning, match="execute arbitrary code"):
        restored = load(tmp_path, legacy_joblib=True)
    text = "please refund refund refund case99999"
    assert restored._cheap(text) == model_compiled._cheap(text)


def test_model_arrays_reject_object_payloads(model_compiled, tmp_path, monkeypatch):
    model_compiled.save(tmp_path)
    model_file = tmp_path / "model.npz"
    np.savez(model_file, word_idf=np.asarray([object()], dtype=object))
    read_manifest_with_updated_file(tmp_path, model_file)
    monkeypatch.setattr("stepdown.artifact.joblib.load", lambda _: pytest.fail("pickle path"))
    with pytest.raises(ArtifactVersionError, match="allow_pickle=False"):
        load(tmp_path)


def test_safe_char_and_word_vectorizers_round_trip(tmp_path):
    compiled = compile_step(
        "with-char",
        model_rows(),
        target_error=0.12,
        shadow_rate=0,
        char_ngrams=True,
    )
    assert compiled.report.thresholds is not None
    compiled.save(tmp_path)
    restored = load(tmp_path)
    assert restored.report == compiled.report
    for text in ("please refund refund refund case99999", "novel", "where is my package"):
        assert restored._cheap(text) == compiled._cheap(text)


def test_offline_signing_verifies_external_key_and_detects_changes(
    rule_compiled,
    tmp_path,
    monkeypatch,
):
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    artifact = tmp_path / "artifact"
    rule_compiled.save(artifact)
    private_key, public_key = tmp_path / "private.pem", tmp_path / "public.pem"
    signing_key = Ed25519PrivateKey.generate()
    private_key.write_bytes(
        signing_key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    public_key.write_bytes(
        signing_key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    with pytest.raises(ArtifactVersionError, match="no readable detached signature"):
        load(artifact, verify_key=public_key)
    with pytest.raises(ArtifactVersionError, match="needs verify_key"):
        load(artifact, require_signature=True)
    assert sign_artifact(artifact, private_key).name == "manifest.sig"
    with pytest.raises(ArtifactVersionError, match="needs verify_key"):
        load(artifact)
    monkeypatch.setenv("STEPDOWN_VERIFY_KEY", str(public_key))
    assert load(artifact, require_signature=True).report == rule_compiled.report
    assert load(artifact, verify_key=public_key).report == rule_compiled.report
    assert main(["inspect", str(artifact), "--verify-key", str(public_key)]) == 0
    (artifact / "manifest.json").write_bytes((artifact / "manifest.json").read_bytes() + b" ")
    with pytest.raises(ArtifactVersionError, match="signature verification failed"):
        load(artifact, verify_key=public_key)
    (artifact / "manifest.sig").write_bytes(b"invalid")
    with pytest.raises(ArtifactVersionError, match="Malformed"):
        load(artifact, verify_key=public_key)


def test_signed_structured_parent_rejects_tampered_child(tmp_path):
    pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}}
    rows = [(str(i % 2), json.dumps({"ok": bool(i % 2)})) for i in range(1500)]
    artifact = tmp_path / "structured"
    compile_step("structured", rows, target_error=0.05, output_schema=schema).save(artifact)
    key = Ed25519PrivateKey.generate()
    private, public = tmp_path / "private.pem", tmp_path / "public.pem"
    private.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.BestAvailableEncryption(b"test-passphrase"),
        )
    )
    public.write_bytes(
        key.public_key().public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
    )
    sign_artifact(artifact, private, password=b"test-passphrase")
    assert load(artifact, verify_key=public)("1") == '{"ok":true}'
    child = artifact / "field-0" / "manifest.json"
    child.write_bytes(child.read_bytes() + b" ")
    with pytest.raises(ArtifactVersionError, match="checksum mismatch"):
        load(artifact, verify_key=public)


def test_rules_loader_rejects_unexpected_statements(rule_compiled, tmp_path):
    rule_compiled.save(tmp_path)
    source = tmp_path / "rules.py"
    source.write_text(source.read_text() + "\nassert False, 'unrecognized generated statement'\n")
    read_manifest_with_updated_file(tmp_path, source)
    with pytest.raises(ArtifactVersionError, match="Unexpected code in rules.py"):
        load(tmp_path)


def test_artifact_keeps_legacy_normalization(tmp_path):
    text = "ß\u0301"
    assert normalize(text, version=1) != normalize(text)
    rows = [Record(text, "label"), Record("other", "second")] * 250
    for row in rows:
        object.__setattr__(row, "normalized_input", normalize(row.input, version=1))
    policy = compile_step("compat", rows, target_error=0.05)
    policy._normalization_version = 1
    policy.save(tmp_path)
    loaded = load(tmp_path)
    assert read_manifest(tmp_path)["normalization_version"] == 1
    assert loaded(text) == "label"
    assert loaded.route_batch([text])[0].answer == "label"


def read_manifest_with_updated_file(directory, payload):
    path = directory / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["sha256"][payload.name] = hashlib.sha256(payload.read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest))
    return manifest


def test_cli_compile_report_inspect_eval(tmp_path, capsys):
    file = tmp_path / "train.jsonl"
    JsonlStore(file).extend(rule_rows())
    out = tmp_path / "build"
    args = ["compile", "--logs", str(file), "--name", "tickets", "--target-error", "0.08"]
    assert main([*args, "--out", str(out)]) == 0
    directory = capsys.readouterr().out.strip()
    assert directory == str(out / "tickets")
    assert main(["report", directory]) == 0
    assert "# Compile report for tickets" in capsys.readouterr().out
    assert main(["inspect", directory]) == 0
    assert json.loads(capsys.readouterr().out)["name"] == "tickets"
    held_out = tmp_path / "test.jsonl"
    held_out.write_text(
        '{"input":"track my package 10000","output":"shipping"}\n'
        '{"input":"hello","output":"hello"}\n',
    )
    command = f'{sys.executable} -c "import sys; print(sys.stdin.read())"'
    assert (
        main(
            [
                "eval",
                directory,
                "--data",
                str(held_out),
                "--fallback-cmd",
                command,
                "--cost-teacher",
                "0.5",
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert result["coverage"] == 0.5 and result["per_tier"]["fallback"]["disagreements"] == 0
    with pytest.raises(SystemExit) as error:
        main([*args, "--out", str(out)])
    assert error.value.code == 2
    assert "not empty" in capsys.readouterr().err
