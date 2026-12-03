#!/usr/bin/env python3
"""Offline BARGAIN 0.1.3: a transductive total-output target, not a cheap-path target."""

import argparse
import importlib.metadata
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))
from BARGAIN import BARGAIN_A, Oracle, Proxy  # noqa: E402 -- source CLI bootstrap

from benchmarks.baselines import Baselines  # noqa: E402 -- source CLI bootstrap
from benchmarks.datasets import load  # noqa: E402 -- source CLI bootstrap
from benchmarks.metrics import measure  # noqa: E402 -- source CLI bootstrap
from benchmarks.reporting import write  # noqa: E402 -- source CLI bootstrap
from benchmarks.run import scenarios  # noqa: E402 -- source CLI bootstrap


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", required=True)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if importlib.metadata.version("bargain") != "0.1.3":
        raise ValueError("Use bargain==0.1.3")
    train, test, labels = load(a.dataset)
    lookup = dict(train + test)
    rows = []
    for seed in range(3):
        for scenario, logged, heldout in scenarios(train, test, labels, seed, a.dataset):
            baseline = Baselines(logged, seed)

            class LocalProxy(Proxy):
                def proxy_func(self, text):
                    vector = baseline.vectorizer.transform([text])
                    if baseline.model is None:
                        return str(baseline.labels[0]), 1.0
                    probabilities = baseline.model.predict_proba(vector)[0]
                    return str(baseline.model.classes_[probabilities.argmax()]), float(
                        probabilities.max()
                    )

            class LabelOracle(Oracle):
                calls = 0

                def oracle_func(self, text, prediction):
                    self.calls += 1
                    return prediction == lookup[text], lookup[text]

            for target in (0.99, 0.97):
                proxy = LocalProxy(verbose=False, max_workers=1)
                oracle = LabelOracle(verbose=False, max_workers=1)
                c = BARGAIN_A(proxy, oracle, target=target, delta=0.05, verbose=False, seed=seed)
                started = time.perf_counter()
                output, used = c.process([x for x, _ in heldout], return_oracle_usage=True)
                elapsed = time.perf_counter() - started
                records = [
                    dict(
                        answer=y,
                        teacher=truth,
                        truth=truth,
                        tier="fallback" if flag else "model",
                        latency_ms=elapsed * 1000 / len(heldout),
                    )
                    for y, flag, (_, truth) in zip(output, used, heldout)
                ]
                rows.append(
                    dict(
                        dataset=a.dataset,
                        scenario=scenario,
                        size=len(logged),
                        seed=seed,
                        epsilon=round(1 - target, 8),
                        observed_total_output_exceedance=int(
                            sum(r["answer"] != r["truth"] for r in records) / len(records)
                            > 1 - target
                        ),
                        method="bargain-transductive",
                        total_output_target=target,
                        oracle_calls_actual=oracle.calls,
                        total_batch_seconds=elapsed,
                        latency_scope="amortized batch, includes adaptive oracle sampling",
                        **measure(records, 1 - target, 0.05, 0, 0.002),
                    )
                )
                print(f"BARGAIN {a.dataset} seed={seed} {scenario} target={target}", flush=True)
    write(
        rows,
        a.out,
        dict(
            teacher="dataset-labels-dev-only",
            teacher_kind="dataset-labels",
            implementation="bargain-0.1.3",
            headline_eligible=False,
            api_cost_usd=0,
            caveat=(
                "BARGAIN learns adaptively on the evaluation batch with a cached oracle. "
                "Target is total output accuracy, not accepted-only disagreement. "
                "Sampling calls are included. This is a different estimand; "
                "do not rank certificates as equivalent."
            ),
        ),
    )


if __name__ == "__main__":
    main()
