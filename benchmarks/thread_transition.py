"""Explicit, evidence-backed checkpoint adoption after a thread-count check.

The transition file registers exact old identities and the new source hashes.
Ordinary resumes still reject changes. Completed measurements retain their
original thread count; this permission applies only to the recorded transition.
"""

import hashlib
import json
import os
from pathlib import Path


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def transition():
    path = os.getenv("STEPDOWN_THREAD_TRANSITION")
    if not path:
        return None
    value = json.loads(Path(path).read_text())
    report = Path(value["equivalence_report"])
    if hashlib.sha256(report.read_bytes()).hexdigest() != value["equivalence_sha256"]:
        raise ValueError("Thread-equivalence evidence changed")
    checked = json.loads(report.read_text())
    if not (
        checked["identical"]
        and checked["exact_comparison"]
        and checked["reference_two_thread_metrics_reproduced"]
        and not checked["differences"]
        and value["from_threads"] == 2
        and value["to_threads"] == 15
    ):
        raise ValueError("Thread transition lacks an exact successful comparison")
    return value


def same_machine(before, after, count):
    # platform.platform() can report arm64-arm or arm64-i386 for this same Mac.
    keys = ("hostname", "system", "architecture", "cpu", "logical_cpus", "gpu", "python")
    return all(before[k] == after[k] for k in keys) and all(
        v == str(count) for v in after["threads"].values()
    )


def allow_stage_transition(previous, current):
    value = transition()
    if not value or previous != value["stage_identity_before"]:
        return False
    expected_jobs = json.loads(
        json.dumps(previous["jobs"]).replace(value["source_before"], value["source_after"])
    )
    return (
        current["jobs"] == expected_jobs
        and current["source_sha256"] == value["benchmark_source_sha256_after"]
        and same_machine(previous["hardware"], current["hardware"], 15)
    )


def allow_tracer_resume(saved_hash, current):
    value = transition()
    if not value:
        return False
    previous = value["tracer_identity_before"]
    expected = dict(previous, runner_sha256=value["tracer_runner_sha256_after"])
    return (
        saved_hash == fingerprint(previous)
        and {k: v for k, v in current.items() if k != "hardware"}
        == {k: v for k, v in expected.items() if k != "hardware"}
        and same_machine(previous["hardware"], current["hardware"], 15)
    )


def metadata():
    value = transition()
    if not value:
        return None
    return {
        k: value[k]
        for k in (
            "changed_at_utc",
            "from_threads",
            "to_threads",
            "equivalence_report",
            "equivalence_sha256",
            "source_before",
            "source_after",
        )
    }
