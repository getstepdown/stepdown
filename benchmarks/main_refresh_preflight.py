"""One full Banking77 config: compare cached and uncached current-main outputs."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from benchmarks.run import atomic_json


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--encoder", required=True)
    p.add_argument("--cache", required=True)
    p.add_argument("--state", type=Path, required=True)
    a = p.parse_args()
    base = a.state / "cache-preflight"
    for kind in ("uncached", "cached"):
        command = [
            sys.executable,
            "-m",
            "benchmarks.run",
            "--dataset",
            "banking77",
            "--teacher",
            "label",
            "--sizes",
            "all",
            "--epsilons",
            "0.01",
            "--seeds",
            "0",
            "--scenarios",
            "iid",
            "--methods",
            "stepdown",
            "--embedding-model",
            a.encoder,
            "--stable-log-order",
            "--resume",
            "--run-id",
            kind,
            "--raw-root",
            str(base / "private"),
            "--out",
            str(base / kind),
        ]
        if kind == "cached":
            command += ["--encoding-cache", a.cache]
        print("Cache preflight:", kind, flush=True)
        subprocess.run(command, check=True, env=dict(os.environ, STEPDOWN_MAX_USD="0"))

    def read(kind, suffix):
        return next((base / "private" / kind).glob("iid-*" + suffix))

    reports = [
        json.loads(read(k, "-compile-report.json").read_text()) for k in ("uncached", "cached")
    ]
    predictions = []
    for kind in ("uncached", "cached"):
        records = [
            json.loads(line) for line in read(kind, "-stepdown.jsonl").read_text().splitlines()
        ]
        predictions.append([(r["answer"], r["tier"]) for r in records])
    identical = reports[0] == reports[1] and predictions[0] == predictions[1]
    atomic_json(
        a.state / "cache-validation.json",
        dict(
            encoding_cache_enabled=identical,
            compile_reports_identical=reports[0] == reports[1],
            all_answers_and_routes_identical=predictions[0] == predictions[1],
            config="Banking77 full, epsilon .01 seed0, current main",
            hardware=reports[0]["hardware"],
            onnxruntime_providers=reports[0]["onnxruntime_providers"],
            api_cost_usd=0,
        ),
    )
    print("Cache enabled:", identical, flush=True)


if __name__ == "__main__":
    main()
