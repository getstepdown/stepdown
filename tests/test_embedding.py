"""Exercise embedding certification and portable artifacts without a network dependency."""

from pathlib import Path

import numpy as np
import pytest
from conftest import model_rows

from stepdown import ArtifactVersionError, Record, Step, compile_step, load
from stepdown.artifact import read_manifest
from stepdown.compiler import _TrainingPlans
from stepdown.config import EMBEDDING
from stepdown.tiers.embedding import LocalEncoder
from stepdown.tiers.encoding_cache import EncodingCache


class _FixtureEncoder:
    def __init__(self, directory):
        self.directory = Path(directory)

    def prepare(self, texts):
        pass

    def finish(self):
        pass

    def encode(self, texts):
        return np.asarray(
            [
                (1.0, 0.0, 0.0)
                if "refund" in text
                else (0.0, 1.0, 0.0)
                if "shipping" in text
                else (0.0, 0.0, 1.0)
                for text in texts
            ]
        )


def test_embedding_roundtrip_and_novelty(monkeypatch, tmp_path):
    assets = tmp_path / "encoder"
    assets.mkdir()
    for name in ("model.onnx", "tokenizer.json", "LICENSE"):
        (assets / name).write_text(f"local fixture {name}")
    monkeypatch.setattr("stepdown.compiler.LocalEncoder", _FixtureEncoder)
    monkeypatch.setattr("stepdown.artifact.LocalEncoder", _FixtureEncoder)
    monkeypatch.setenv("STEPDOWN_EMBEDDING_MODEL", str(assets))

    step = Step("embedding", lambda _: "teacher", tmp_path / "log.jsonl")
    step.record((row.input, row.output) for row in model_rows())
    compiled = step.compile(target_error=0.12, shadow_rate=0)
    known = "please refund refund refund case99999"
    prediction = compiled.route(known)
    unseen = compiled.route("please reset my password")
    assert (prediction.answer, prediction.tier) == ("refund", "model")
    assert unseen.tier == "fallback" and unseen.reason == "no_neighbor_overlap"
    assert compiled.report.thresholds["novelty_p"] == EMBEDDING.broad_novelty_floor
    assert compiled.report.model_backend == "tfidf+bge"

    target = tmp_path / "artifact"
    compiled.save(target)
    manifest = read_manifest(target)
    assert manifest["embedding_backend"] == "bge-onnx"
    assert "embedding/model.onnx" in manifest["sha256"]
    assert "embedding/tokenizer.json" in manifest["sha256"]
    assert "embedding/LICENSE" in manifest["sha256"]
    with pytest.raises(ArtifactVersionError, match="Unpinned ONNX bundle"):
        load(target)
    restored = load(target, fallback=lambda _: "teacher", allow_custom_encoder=True)
    assert restored(known) == prediction.answer
    assert restored.route("please reset my password").tier == "fallback"
    (target / "embedding" / "model.onnx").write_text("modified")
    with pytest.raises(ArtifactVersionError, match="embedding/model.onnx"):
        load(target)


def test_encoder_requires_local_assets(tmp_path):
    with pytest.raises(FileNotFoundError, match="Expected local model.onnx"):
        LocalEncoder(tmp_path)


def test_encoding_cache_requires_exact_batch_order_and_round_trips_bits(tmp_path):
    model = tmp_path / "model.onnx"
    model.write_bytes(b"model revision one")
    cache = EncodingCache(tmp_path / "cache", [model], "runtime:2")
    features = np.arange(2 * 384, dtype=np.float32).reshape(2, 384)
    path = cache.path(["a", "longer"])
    assert cache.read(path, 2) is None
    cache.write(path, features)
    assert np.array_equal(cache.read(path, 2), features)
    assert cache.read(cache.path(["longer", "a"]), 2) is None
    assert cache.read(path, 1) is None
    path.write_bytes(b"broken")
    assert cache.read(path, 2) is None
    model.write_bytes(b"model revision two")
    assert EncodingCache(tmp_path / "cache", [model], "runtime:2").path(["a", "longer"]) != path


def test_reusing_embedding_folds_preserves_exact_certification(tmp_path):
    encoder = _FixtureEncoder(tmp_path)
    labels = ("refund", "shipping", "identity", "charges", "address", "card")
    rows = [
        Record(f"{label} ref{i} {label} case{i}", label)
        for i in range(900)
        for label in (labels[i % len(labels)],)
    ]
    cache = _TrainingPlans()
    for epsilon in (0.08, 0.12):
        expected = compile_step(
            "training",
            rows,
            target_error=epsilon,
            shadow_rate=0,
            _prepared_encoder=encoder,
        )
        cached = compile_step(
            "training",
            rows,
            target_error=epsilon,
            shadow_rate=0,
            _prepared_encoder=encoder,
            _training_plans=cache,
        )
        assert cached.report == expected.report
    assert len(cache.classes) == 1
    assert len(cache.requests) == 1
