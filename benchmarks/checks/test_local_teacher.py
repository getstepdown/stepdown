"""Local adapter checks use tiny verified fixtures and fakes, never real weights."""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from benchmarks.teachers.local import LabelTrie, LocalTeacher, digest, sha256_file


@pytest.fixture
def model(tmp_path):
    directory = tmp_path / "model"
    directory.mkdir()
    config = directory / "config.json"
    config.write_text('{"model_type":"test"}')
    spec = {
        "repo_id": "test/open-weights",
        "revision": "1" * 40,
        "license": "Apache-2.0",
        "tested_version": "unused-mock",
        "files": [
            {
                "filename": "config.json",
                "size": config.stat().st_size,
                "sha256": sha256_file(config),
            }
        ],
    }
    return directory, spec


def make_teacher(model, tmp_path, labels=None, backend=None):
    directory, spec = model
    return LocalTeacher(
        labels or ["a", "b"],
        directory,
        tmp_path / "cache",
        backend=backend or Mock(classify=Mock(return_value="a")),
        spec=spec,
    )


def test_trie_accepts_only_enum_and_handles_prefixes_and_eos():
    trie = LabelTrie([[1, 2], [1, 2, 3], [4]], [99])
    assert trie.allowed([]) == [1, 4]
    assert trie.allowed([1]) == [2]
    assert trie.allowed([1, 2]) == [3, 99]
    assert trie.allowed([1, 2, 3]) == [99]
    assert trie.allowed([1, 2, 99]) == [99]
    with pytest.raises(ValueError, match="grammar"):
        trie.allowed([3])
    with pytest.raises(ValueError):
        LabelTrie([[99]], [99])


def test_local_cache_binds_model_labels_text_and_repeat_slot(model, tmp_path):
    backend = Mock(classify=Mock(return_value="a"))
    teacher = make_teacher(model, tmp_path, backend=backend)
    assert teacher.label(["private input"], ["a", "b"]) == ["a"]
    assert teacher.label(["private input"], ["a", "b"]) == ["a"]
    assert backend.classify.call_count == 1
    assert teacher.label(["private input"], ["a", "b"], slot="repeat-1") == ["a"]
    assert teacher.label(["private input"], ["a", "b"], slot="repeat-2") == ["a"]
    assert backend.classify.call_count == 3
    assert teacher.estimate_cost(["input"]) == 0
    assert teacher.provenance()["inference_mode"] == "mock"
    assert teacher.provenance()["model_id"] == "test/open-weights@" + "1" * 40
    for path in (tmp_path / "cache").glob("*.json"):
        assert "private input" not in path.read_text()
    changed = make_teacher(model, tmp_path, labels=["a", "c"])
    assert changed.prompt_hash != teacher.prompt_hash
    assert digest([teacher.model_id, "text"]) != digest([teacher.model_id, "other"])


def test_local_checksum_failure_precedes_any_backend_call(model, tmp_path):
    directory, spec = model
    (directory / "config.json").write_text("tampered")
    backend = Mock()
    with pytest.raises(ValueError, match="checksum"):
        LocalTeacher(["a"], directory, tmp_path / "cache", backend=backend, spec=spec)
    backend.classify.assert_not_called()


def test_local_never_substitutes_model_or_ground_truth(model, tmp_path):
    directory, spec = model
    with pytest.raises(ValueError, match="no silent substitution"):
        LocalTeacher(["a"], directory, tmp_path / "cache", model_id="other", spec=spec)
    teacher = make_teacher(model, tmp_path, backend=Mock(classify=Mock(return_value="outside")))
    with pytest.raises(ValueError, match="outside vocabulary"):
        teacher.label(["anything"], ["a", "b"])
    assert not list((tmp_path / "cache").glob("*.json"))


def test_local_resource_gate_precedes_runtime_load(tmp_path, monkeypatch):
    from benchmarks import run
    from benchmarks.teachers import local

    factory = Mock(side_effect=AssertionError("must not load weights"))
    monkeypatch.setattr(local, "LocalTeacher", factory)
    args = SimpleNamespace(sizes="all", seeds="0", dataset="smoke", max_local_labels=1)
    with pytest.raises(ValueError, match="Local run needs"):
        run.local_labels(args, [("one", "a"), ("two", "b")], [("test", "a")], ["a", "b"])
    factory.assert_not_called()


def test_local_cache_rejects_corruption_and_concurrent_run(model, tmp_path):
    teacher = make_teacher(model, tmp_path)
    teacher.label(["text"], ["a", "b"])
    path = next((tmp_path / "cache").glob("*.json"))
    item = json.loads(path.read_text())
    item["prompt_hash"] = "wrong"
    path.write_text(json.dumps(item))
    with pytest.raises(ValueError, match="Invalid local teacher cache"):
        teacher.label(["text"], ["a", "b"])
    (tmp_path / "cache/.local-labeling.lock").write_text("busy")
    with pytest.raises(PermissionError, match="locked"):
        teacher.label(["text"], ["a", "b"])


def test_large_local_quality_gate_binds_dataset_model_prompt_and_minimum_sample(tmp_path):
    from benchmarks.run import check_teacher_quality

    teacher = SimpleNamespace(model_id="pinned@revision", prompt_hash="prompt")
    path = tmp_path / "quality.json"
    report = dict(
        dataset="banking77",
        n_test=1000,
        accuracy=0.8,
        teacher_model=teacher.model_id,
        prompt_hash="prompt",
    )
    path.write_text(json.dumps(report))
    check_teacher_quality(path, teacher, "banking77")
    for field, value in [
        ("accuracy", 0.799),
        ("n_test", 999),
        ("teacher_model", "other"),
        ("prompt_hash", "changed"),
    ]:
        path.write_text(json.dumps(dict(report, **{field: value})))
        with pytest.raises(ValueError, match="quality gate failed"):
            check_teacher_quality(path, teacher, "banking77")
    with pytest.raises(ValueError, match="requires"):
        check_teacher_quality(None, teacher, "banking77")
