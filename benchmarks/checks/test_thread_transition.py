import copy
import hashlib
import json

import pytest

from benchmarks.thread_transition import (
    allow_stage_transition,
    allow_tracer_resume,
    fingerprint,
    transition,
)


def test_transition_requires_exact_evidence_identity_and_machine(tmp_path, monkeypatch):
    evidence = tmp_path / "summary.json"
    evidence.write_text(
        json.dumps(
            dict(
                identical=True,
                exact_comparison=True,
                reference_two_thread_metrics_reproduced=True,
                differences=[],
            )
        )
    )
    hardware = dict(
        hostname="one-mac",
        system="Darwin",
        architecture="arm64",
        cpu="M5 Pro",
        logical_cpus=15,
        gpu="unused",
        python="3.12",
        threads={"OMP_NUM_THREADS": "2"},
    )
    before = dict(hardware=hardware, args={"seed": "0"}, runner_sha256="old")
    stage_before = dict(hardware=hardware, jobs=["old-source/run.py"], source_sha256="old")
    registration = dict(
        equivalence_report=str(evidence),
        equivalence_sha256=hashlib.sha256(evidence.read_bytes()).hexdigest(),
        from_threads=2,
        to_threads=15,
        tracer_identity_before=before,
        tracer_runner_sha256_after="new",
        stage_identity_before=stage_before,
        source_before="old-source",
        source_after="new-source",
        benchmark_source_sha256_after="new-source-hash",
    )
    path = tmp_path / "transition.json"
    path.write_text(json.dumps(registration))
    monkeypatch.setenv("STEPDOWN_THREAD_TRANSITION", str(path))
    after = copy.deepcopy(before)
    after["hardware"]["threads"]["OMP_NUM_THREADS"] = "15"
    after["runner_sha256"] = "new"
    old_hash = fingerprint(before)
    assert allow_tracer_resume(old_hash, after)
    assert not allow_tracer_resume("unrelated-checkpoint", after)
    wrong = copy.deepcopy(after)
    wrong["args"]["seed"] = "1"
    assert not allow_tracer_resume(old_hash, wrong)
    wrong = copy.deepcopy(after)
    wrong["hardware"]["hostname"] = "another-mac"
    assert not allow_tracer_resume(old_hash, wrong)
    wrong = copy.deepcopy(after)
    wrong["runner_sha256"] = "unregistered-source"
    assert not allow_tracer_resume(old_hash, wrong)
    stage_after = dict(
        hardware=after["hardware"], jobs=["new-source/run.py"], source_sha256="new-source-hash"
    )
    assert allow_stage_transition(stage_before, stage_after)
    stage_after["jobs"] = ["new-source/different-config.py"]
    assert not allow_stage_transition(stage_before, stage_after)
    evidence.write_text("changed evidence")
    with pytest.raises(ValueError, match="evidence changed"):
        transition()


def test_no_implicit_thread_transition(monkeypatch):
    monkeypatch.delenv("STEPDOWN_THREAD_TRANSITION", raising=False)
    assert transition() is None
    assert not allow_tracer_resume("old", {})
    assert not allow_stage_transition({}, {})
