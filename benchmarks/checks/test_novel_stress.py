import json

from benchmarks.novel_stress import counts, update


def test_novel_denominator_and_undefined_conditional_error():
    rows = [
        dict(truth="new", answer="old", tier="model"),
        dict(truth="new", answer="new", tier="fallback"),
        dict(truth="old", answer="old", tier="model"),
    ]
    result = counts(rows, {"new"})
    assert result["novel_count"] == 2
    assert result["novel_coverage"] == 0.5
    assert result["novel_wrong_answer_rate"] == 0.5
    assert result["novel_accepted_error"] == 1
    result = counts(rows[1:], {"new"})
    assert result["novel_wrong_answer_rate"] == 0
    assert result["novel_accepted_error"] is None


def test_three_seeds_with_different_pool_sizes_and_missing_subset_breakdown(tmp_path):
    hardware = dict(
        machine="mac", cpu="cpu", gpu="gpu", onnxruntime_provider="CPUExecutionProvider"
    )
    for seed in range(3):
        for case in ("unseen-class", "subset-to-full"):
            row = dict(
                dataset="banking77",
                scenario=case,
                size=8000 + seed,
                epsilon=0.03,
                seed=seed,
                method="tracer-no-gbt",
                n_cheap=1,
                n_test=4 if case == "unseen-class" else 10,
                cheap_disagreement=1,
                **hardware,
            )
            folder = tmp_path / "data/r2/tracer-checkpoints/banking77-tracer-no-gbt-default"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{case}-{seed}.json").write_text(json.dumps(dict(rows=[row])))
            raw = tmp_path / "data/r2/overnight/private-raw/r2-overnight-b-banking77-stepdown"
            raw.mkdir(parents=True, exist_ok=True)
            records = [dict(truth="novel", answer="novel", tier="fallback", **hardware)] * 4
            if case == "subset-to-full":
                records += [dict(truth="known", answer="known", tier="model", **hardware)] * 6
            (raw / f"{case}-{8000 + seed}-0.03-{seed}-stepdown.jsonl").write_text(
                "\n".join(json.dumps(r) for r in records)
            )
    details = update(tmp_path)
    unseen = [r for r in details if r["scenario"] == "unseen-class"]
    assert len(unseen) == 3
    assert all(r["tracer"]["novel_wrong_answer_rate"] == 0.25 for r in unseen)
    assert all(r["stepdown"]["novel_accepted_error"] is None for r in unseen)
    subset = [r for r in details if r["scenario"] == "subset-to-full"]
    assert all(r["tracer"] is None for r in subset)
    assert all(r["stepdown"]["novel_count"] == 4 for r in subset)
    report = json.loads((tmp_path / "results/r2-vs-tracer/novel-class.json").read_text())
    panels = [p for p in report["panels"] if p["complete"]]
    assert len(panels) == 1
    assert panels[0]["paired_seeds"] == [0, 1, 2]
    assert not report["complete"]


def test_detached_wrapper_has_three_retries_and_fixed_threads(tmp_path):
    import os
    import subprocess
    from pathlib import Path

    source = Path(__file__).resolve().parents[2]
    stub = tmp_path / "python"
    calls = tmp_path / "calls"
    stub.write_text(
        "#!/bin/bash\n"
        + 'printf "%s %s %s\\n" "$OMP_NUM_THREADS" "$STEPDOWN_ONNX_THREADS" "$*" >> "'
        + str(calls)
        + '"\nexit 2\n'
    )
    stub.chmod(0o700)
    state = tmp_path / "state"
    result = subprocess.run(
        [
            "bash",
            str(source / "benchmarks/novel_stress.sh"),
            str(source),
            str(stub),
            str(tmp_path),
            "12345",
            "encoder",
            "cache",
            str(state),
        ],
        env=dict(os.environ),
        timeout=10,
    )
    assert result.returncode == 1
    rows = calls.read_text().splitlines()
    assert len(rows) == 4
    assert all(
        r.startswith("15 15 ") and "--resume" in r and "--follow-pid 12345" in r for r in rows
    )
    assert "exhausted three retries" in (state / "STATUS.txt").read_text()
