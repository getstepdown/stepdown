#!/usr/bin/env python3
"""One resumable stage of the trimmed, single-machine overnight queue."""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from benchmarks.hardware import machine
from benchmarks.thread_transition import allow_stage_transition
from benchmarks.thread_transition import metadata as thread_metadata

ROOT = Path(__file__).resolve().parents[1]


def tasks(stage, datasets, embedding, cache, out_root, state, competitor_python):
    jobs = []

    def core(name, dataset, sizes, seeds, scenarios, methods="all"):
        out = out_root / "dev" / os.getenv("STEPDOWN_RESULTS_NAME", "r2-overnight") / stage / name
        args = [
            "--dataset",
            dataset,
            "--teacher",
            "label",
            "--sizes",
            sizes,
            "--epsilons",
            "0.01,0.03",
            "--seeds",
            seeds,
            "--scenarios",
            scenarios,
            "--embedding-model",
            embedding,
            "--stable-log-order",
            "--methods",
            methods,
            "--resume",
            "--run-id",
            os.getenv("STEPDOWN_RUN_PREFIX", "r2-overnight") + "-" + stage + "-" + name,
            "--raw-root",
            state / "private-raw",
            "--out",
            out,
        ]
        if cache:
            args += ["--encoding-cache", cache]
        jobs.append(
            dict(
                name=name,
                command=[sys.executable, str(ROOT / "benchmarks/run.py"), *map(str, args)],
                output=str(out),
            )
        )

    if stage == "a":
        for dataset in ("banking77", "clinc150"):
            core(
                dataset + "-scale", dataset, "all", ",".join(map(str, range(50))), "iid", "stepdown"
            )
    elif stage == "b":
        for dataset in ("banking77", "clinc150"):
            core(
                dataset + "-stepdown",
                dataset,
                "all",
                "0,1,2",
                "all",
                "stepdown" if os.getenv("STEPDOWN_SEEDED_COMPARISON") else "all",
            )
            for variant in ("default", "tuned"):
                out = (
                    out_root
                    / "dev"
                    / os.getenv("STEPDOWN_RESULTS_NAME", "r2-overnight")
                    / "b"
                    / (
                        dataset
                        + "-tracer-no-gbt-"
                        + ("order-seeded-" if os.getenv("STEPDOWN_SEEDED_COMPARISON") else "")
                        + variant
                    )
                )
                args = [
                    "--dataset",
                    dataset,
                    "--skip-gbt",
                    "--single-target-frontier",
                    "--stable-log-order",
                    "--resume",
                    "--embedding-model",
                    embedding,
                    "--sizes",
                    "all",
                    "--targets",
                    "0.99,0.97" if os.getenv("STEPDOWN_SEEDED_COMPARISON") else "0.99,0.97,0.90",
                    "--seeds",
                    "0,1,2",
                    "--out",
                    out,
                ]
                if cache:
                    args += ["--encoding-cache", cache]
                if os.getenv("STEPDOWN_SEEDED_COMPARISON"):
                    args.append("--input-order-seeded")
                if variant == "tuned":
                    args.append("--tuning-pass")
                jobs.append(
                    dict(
                        name=out.name,
                        command=[
                            competitor_python,
                            str(ROOT / "benchmarks/competitors/tracer/run.py"),
                            *map(str, args),
                        ],
                        output=str(out),
                    )
                )
    else:
        for dataset in datasets:
            core(dataset + "-matrix", dataset, "1000,3000,10000,all", "0,1,2", "all")
    if stage == "b" and os.getenv("STEPDOWN_SEEDED_COMPARISON"):
        jobs.sort(key=lambda job: not job["name"].endswith("-stepdown"))
    return jobs


def atomic_json(path, payload):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n")
    temporary.replace(path)


def status(path, message):
    line = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " " + message
    with path.open("a") as handle:
        handle.write(line + "\n")
    print(line, flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", choices=["a", "b", "c"], required=True)
    p.add_argument("--embedding-model", required=True)
    p.add_argument("--encoding-cache", type=Path)
    p.add_argument("--cache-validation", type=Path, required=True)
    p.add_argument("--competitor-python", required=True)
    p.add_argument("--out-root", type=Path, required=True)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--status-file", type=Path, required=True)
    p.add_argument("--resume", action="store_true", required=True)
    p.add_argument(
        "--reuse-stage",
        type=Path,
        help="Adopt completed compatible jobs from this previous stage directory",
    )
    p.add_argument("--datasets", default="banking77,clinc150,sms_spam,uci_sentiment,uci_products")
    a = p.parse_args()
    a.state.mkdir(parents=True, exist_ok=True)
    env = dict(
        os.environ,
        STEPDOWN_STAGE=a.stage,
        STEPDOWN_STATUS_FILE=str(a.status_file),
        STEPDOWN_MAX_USD="0",
    )
    for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "TRACER_CLOUD_KEY"):
        env.pop(key, None)
    validation = json.loads(a.cache_validation.read_text())
    cache = a.encoding_cache if validation.get("encoding_cache_enabled") else None
    if a.encoding_cache and not cache:
        status(a.status_file, "Cache equivalence failed: using uncached inference.")
    hardware = machine()
    jobs = tasks(
        a.stage,
        a.datasets.split(","),
        a.embedding_model,
        cache,
        a.out_root,
        a.state,
        a.competitor_python,
    )
    identity = dict(
        jobs=jobs,
        hardware=hardware,
        source_sha256=hashlib.sha256(
            b"".join(p.read_bytes() for p in sorted((ROOT / "benchmarks").rglob("*.py")))
        ).hexdigest(),
    )
    stage_state = a.state / a.stage
    stage_state.mkdir(exist_ok=True)
    identity_path = stage_state / "identity.json"
    previous_identity = json.loads(identity_path.read_text()) if identity_path.exists() else None
    if (
        previous_identity
        and previous_identity != identity
        and not allow_stage_transition(previous_identity, identity)
    ):
        raise ValueError(
            "Stage machine, threads, source or commands changed; cannot mix study runs"
        )
    atomic_json(identity_path, identity)
    started = time.time()
    failures = []
    for index, job in enumerate(jobs, 1):
        if a.reuse_stage and (a.reuse_stage / (job["name"] + ".json")).exists():
            old = json.loads((a.reuse_stage / (job["name"] + ".json")).read_text())
            meta_path = Path(old["output"]) / "metadata.json"
            if old.get("completed") and meta_path.exists():
                meta = json.loads(meta_path.read_text())
                actual = meta["hardware"]
                keys = ("hostname", "system", "architecture", "cpu", "logical_cpus", "gpu")
                if any(actual[k] != hardware[k] for k in keys):
                    raise ValueError("Cannot reuse another physical machine's study")
                import stepdown

                current_core = hashlib.sha256(
                    b"".join(
                        path.relative_to(Path(stepdown.__file__).parent).as_posix().encode()
                        + b"\0"
                        + path.read_bytes()
                        for path in sorted(Path(stepdown.__file__).parent.rglob("*.py"))
                    )
                ).hexdigest()
                if meta["core_source_sha256"] != current_core:
                    raise ValueError("Cannot adopt a job from different core code")
                # Retain the already-completed Stepdown job and its original diagnostics.
                if job["name"] != "banking77-stepdown":
                    raise ValueError("Unsupported completed-job adoption")
                expected = dict(
                    dataset="banking77",
                    teacher="label",
                    sizes="all",
                    epsilons="0.01,0.03",
                    seeds="0,1,2",
                    scenarios="all",
                    methods="all",
                    stable_log_order=True,
                )
                if any(meta["args"].get(k) != value for k, value in expected.items()):
                    raise ValueError("Cannot adopt differently configured Stepdown settings")
                if actual["threads"] != hardware["threads"]:
                    raise ValueError("Cannot adopt different thread settings")
                adopted = dict(
                    old, adopted_from=str(a.reuse_stage), prior_seconds=old["seconds"], seconds=0
                )
                atomic_json(stage_state / (job["name"] + ".json"), adopted)
                status(
                    a.status_file,
                    f"stage b: retained compatible completed {job['name']}; "
                    f"prior seconds={old['seconds']:.1f}",
                )
                continue
        record = stage_state / (job["name"] + ".json")
        if record.exists() and json.loads(record.read_text()).get("completed"):
            previous = json.loads(record.read_text())
            if previous["returncode"]:
                failures.append(job["name"])
            status(
                a.status_file,
                f"stage {a.stage}: resumed completed job {index}/{len(jobs)} {job['name']}",
            )
            continue
        status(a.status_file, f"CURRENT stage {a.stage}: job {index}/{len(jobs)} {job['name']}")
        began = time.time()
        with (stage_state / (job["name"] + ".log")).open("a") as log:
            result = subprocess.run(
                job["command"], cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT
            )
        output = Path(job["output"])
        metadata = output / "metadata.json"
        scientific_failure = (
            result.returncode == 2
            and metadata.exists()
            and bool(json.loads(metadata.read_text()).get("stress_failures"))
        )
        complete = result.returncode == 0 or scientific_failure
        payload = dict(
            job,
            completed=complete,
            returncode=result.returncode,
            scientific_failure=scientific_failure,
            seconds=time.time() - began,
            hardware=hardware,
            thread_transition=thread_metadata() if a.stage == "b" else None,
        )
        atomic_json(record, payload)
        status(
            a.status_file,
            f"stage {a.stage}: DONE {job['name']} rc={result.returncode} "
            f"seconds={payload['seconds']:.1f}",
        )
        if result.returncode:
            failures.append(job["name"])
        if not complete:
            status(
                a.status_file,
                f"ERROR stage {a.stage}: infrastructure failure; shell will retry with --resume; "
                f"see {stage_state / (job['name'] + '.log')}",
            )
            return 2
    payload = dict(
        stage=a.stage,
        completed=True,
        failures=failures,
        seconds_this_attempt=time.time() - started,
        hardware=hardware,
        thread_transition=thread_metadata() if a.stage == "b" else None,
        api_cost_usd=0,
    )
    atomic_json(stage_state / "summary.json", payload)
    status(a.status_file, f"stage {a.stage}: COMPLETE; scientific failures={failures}")
    if a.stage == "b":
        from benchmarks.compare_accepted_error import update

        update(ROOT)
    return 3 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
