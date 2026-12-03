"""Offline public-API seed plumbing probe and real-corpus split fingerprints."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np
import tracer
import tracer.api

from benchmarks.competitors.tracer.seeding import split_audit
from benchmarks.datasets import load


def probe(out):
    observed = []
    original = tracer.api.fit_frontier

    def inspect(*args, **kwargs):
        frontier, split = original(*args, **kwargs)
        observed.append(
            dict(
                forwarded_kwargs=sorted(kwargs),
                partitions={
                    k: hashlib.sha256(split["X_" + k].tobytes()).hexdigest()
                    for k in ("train", "val", "cal")
                },
            )
        )
        return frontier, split

    with tempfile.TemporaryDirectory() as temp:
        directory = Path(temp)
        source = directory / "traces.jsonl"
        source.write_text(
            "".join(
                json.dumps(dict(input=f"smoke unique input {i}", teacher=str(i % 3))) + "\n"
                for i in range(120)
            )
        )
        vectors = np.random.default_rng(123).normal(size=(120, 8)).astype(np.float32)
        for seed in (0, 1, 2):
            with patch.object(tracer.api, "fit_frontier", inspect):
                tracer.fit(
                    source,
                    artifact_dir=directory / str(seed),
                    embeddings=vectors.copy(),
                    config=tracer.FitConfig(
                        seed=seed,
                        verbose=False,
                        max_fit_labels=90,
                        frontier_targets=(0.97,),
                        target_teacher_agreement=0.97,
                        skip_candidates=(
                            "logreg_c1",
                            "logreg_c10",
                            "sgd_log",
                            "mlp_1h",
                            "mlp_2h",
                            "dt",
                            "rf",
                            "et",
                            "gbt",
                            "xgb",
                        ),
                    ),
                )
    assert all("seed" not in r["forwarded_kwargs"] for r in observed)
    assert len({json.dumps(r["partitions"], sort_keys=True) for r in observed}) == 1
    datasets = {}
    for name in ("banking77", "clinc150"):
        train, _, _ = load(name)
        values = {
            kind: [split_audit(train, seed, 8000, enabled) for seed in (0, 1, 2)]
            for kind, enabled in [("stable_order", False), ("paired_input_permutation", True)]
        }
        for kind, expected in [("stable_order", 1), ("paired_input_permutation", 3)]:
            for partition in ("train", "val", "cal"):
                assert (
                    len({r["partitions"][partition]["membership_sha256"] for r in values[kind]})
                    == expected
                )
        datasets[name] = values
    from benchmarks.hardware import machine

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        json.dumps(
            dict(
                public_api_smoke_probe=observed,
                datasets=datasets,
                conclusion="FitConfig.seed ignored; stable-order IID has one effective split; "
                "public paired-input permutation yields three distinct partitions.",
                tracer_version="0.3.3",
                hardware=machine(),
                api_cost_usd=0,
                source_sha256={
                    str(Path(p).name): hashlib.sha256(Path(p).read_bytes()).hexdigest()
                    for p in (tracer.api.__file__, original.__code__.co_filename)
                },
            ),
            indent=2,
        )
        + "\n"
    )
    print(
        "PASS: public seed not forwarded; stable-order split count=1; "
        "input-permuted split count=3 for both full datasets."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    probe(parser.parse_args().out)
