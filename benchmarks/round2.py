#!/usr/bin/env python3
"""Sequential, resumable $0 round-two job queue. Run in background with a log.

Every job preserves all results even when a stress guard returns 2. This driver
continues other datasets after that expected scientific failure, and exits 2 at
the end if any job failed. No model/provider fallback is allowed.
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ["banking77", "clinc150", "sms_spam", "uci_sentiment"]


def jobs(datasets, embedding):
    for dataset in datasets:
        yield dict(
            name=dataset + "-matrix",
            args=[
                "--dataset",
                dataset,
                "--teacher",
                "label",
                "--sizes",
                "1000,3000,10000,all",
                "--epsilons",
                "0.01,0.03",
                "--seeds",
                "0,1,2",
                "--embedding-model",
                embedding,
            ],
        )
        for mode in ("lexical", "embedding"):
            yield dict(
                name=dataset + "-scale-" + mode,
                args=[
                    "--dataset",
                    dataset,
                    "--teacher",
                    "label",
                    "--sizes",
                    "all",
                    "--epsilons",
                    "0.01,0.03",
                    "--seeds",
                    ",".join(map(str, range(50))),
                    "--embedding-model",
                    embedding if mode == "embedding" else "",
                    "--scenarios",
                    "iid",
                ],
            )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--embedding-model", required=True)
    p.add_argument("--datasets", default=",".join(DATASETS))
    p.add_argument("--out", type=Path, default=ROOT / "results/dev/r2-generalization")
    p.add_argument("--state", type=Path, default=ROOT / "data/r2/queue")
    args = p.parse_args()
    args.state.mkdir(parents=True, exist_ok=True)
    lock = args.state / "running.lock"
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    failures = []
    try:
        for job in jobs(args.datasets.split(","), args.embedding_model):
            state = args.state / (job["name"] + ".json")
            if state.exists() and json.loads(state.read_text()).get("finished"):
                saved = json.loads(state.read_text())
                if saved["returncode"] != 0:
                    failures.append(job["name"])
                print("Already finished " + job["name"], flush=True)
                continue
            print(
                time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + " START " + job["name"],
                flush=True,
            )
            command = [
                sys.executable,
                str(ROOT / "benchmarks/run.py"),
                *job["args"],
                "--resume",
                "--run-id",
                "r2-" + job["name"],
                "--out",
                str(args.out / job["name"]),
            ]
            started = time.time()
            env = dict(
                os.environ, OPENBLAS_NUM_THREADS="2", OMP_NUM_THREADS="2", MKL_NUM_THREADS="2"
            )
            with (args.state / (job["name"] + ".log")).open("a") as log:
                result = subprocess.run(
                    command, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT
                )
            metadata = args.out / job["name"] / "metadata.json"
            scientific_failure = (
                result.returncode == 2
                and metadata.exists()
                and bool(json.loads(metadata.read_text()).get("stress_failures"))
            )
            finished = result.returncode == 0 or scientific_failure
            report = dict(
                finished=finished,
                command=command,
                returncode=result.returncode,
                seconds=time.time() - started,
            )
            temporary = state.with_suffix(".tmp")
            temporary.write_text(json.dumps(report, indent=2))
            temporary.replace(state)
            if result.returncode:
                failures.append(job["name"])
            if not finished:
                print("Infrastructure failure; inspect log and resume after fixing.", flush=True)
                return 2
            print(
                f"DONE {job['name']} rc={result.returncode} seconds={report['seconds']:.1f}",
                flush=True,
            )
        (args.state / "status.json").write_text(json.dumps(dict(finished=True, failures=failures)))
        return 2 if failures else 0
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
