#!/usr/bin/env python3
"""Measure synthetic repetition effects using lexical core, five baselines, three seeds."""

import argparse
import tempfile
import time
from pathlib import Path

import stepdown as sd
from benchmarks.baselines import Baselines
from benchmarks.datasets import load
from benchmarks.metrics import measure
from benchmarks.reporting import write
from benchmarks.traffic import describe, stream


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", default="banking77")
    p.add_argument("--out", type=Path, default=Path("results/dev/r2-traffic"))
    a = p.parse_args()
    train, _, labels = load(a.dataset)
    rows = []
    streams = []
    for seed in range(3):
        for repeat in (0, 0.2, 0.5, 0.8):
            for drift in (False, True):
                traffic = stream(
                    train, 4000, seed=seed, repeat_rate=repeat, drift=drift, boilerplate=False
                )
                logged = [(r.text, r.label) for r in traffic[:3000]]
                test = traffic[3000:]
                lookup = {}
                for request in traffic:
                    if request.text in lookup and lookup[request.text] != request.label:
                        raise ValueError("Synthetic augmentation created conflicting labels")
                    lookup[request.text] = request.label
                baseline = Baselines(logged, seed)
                started = time.perf_counter()
                c = sd.compile_step(
                    records=logged,
                    name="traffic",
                    fallback=lookup.__getitem__,
                    target_error=0.01,
                    confidence=0.95,
                    seed=seed,
                    shadow_rate=0,
                    embedding_model="",
                )
                seconds = time.perf_counter() - started
                with tempfile.TemporaryDirectory() as scratch:
                    artifact = Path(scratch) / "artifact"
                    c.save(artifact)
                    size = sum(f.stat().st_size for f in artifact.rglob("*") if f.is_file())
                for method in (
                    "teacher-only",
                    "small-model",
                    "naive-0.9",
                    "semantic-cache",
                    "stepdown",
                ):
                    records = []
                    for row in test:
                        if method == "stepdown":
                            r = c.route(row.text)
                            answer, tier, latency = r.answer, r.tier, r.latency_ms
                        else:
                            answer, tier, latency = baseline.route(
                                row.text, method, lookup.__getitem__
                            )
                        records.append(
                            dict(
                                answer=answer,
                                tier=tier,
                                latency_ms=latency,
                                truth=row.label,
                                teacher=row.label,
                            )
                        )
                    rows.append(
                        dict(
                            dataset=a.dataset,
                            scenario=f"repeat={repeat};drift={drift}",
                            size=3000,
                            epsilon=0.01,
                            seed=seed,
                            method=method,
                            repeat_rate=repeat,
                            drift=drift,
                            compile_seconds=seconds if method == "stepdown" else None,
                            artifact_bytes=size if method == "stepdown" else None,
                            **measure(
                                records, 0.01, 0.05, 0.02 if method == "stepdown" else 0, 0.002
                            ),
                        )
                    )
                streams.append(
                    dict(seed=seed, repeat_rate=repeat, drift=drift, **describe(traffic))
                )
                print(f"Finished seed={seed} repeat={repeat} drift={drift}", flush=True)
    write(
        rows,
        a.out,
        dict(
            teacher="dataset-labels-dev-only",
            teacher_kind="dataset-labels",
            implementation="core",
            headline_eligible=False,
            api_cost_usd=0,
            streams=streams,
            caveat=(
                "Synthetic correlated replay; inherited augmentation labels; "
                "drift outside guarantee."
            ),
        ),
    )

    import statistics

    from benchmarks.reporting import plt

    fig, ax = plt.subplots(figsize=(7, 4))
    for drift in (False, True):
        values = [
            [
                r["coverage"]
                for r in rows
                if r["method"] == "stepdown" and r["drift"] == drift and r["repeat_rate"] == rate
            ]
            for rate in (0, 0.2, 0.5, 0.8)
        ]
        ax.errorbar(
            [0, 0.2, 0.5, 0.8],
            [statistics.mean(v) for v in values],
            yerr=[statistics.stdev(v) for v in values],
            marker="o",
            capsize=3,
            label=f"drift={drift}",
        )
    ax.set(
        xlabel="Requested repeat-event probability",
        ylabel="Cheap coverage",
        ylim=(-0.02, 1.02),
        title="Synthetic traffic, label teacher, dev only",
    )
    ax.legend()
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(a.out / ("coverage-vs-repetition." + ext))
    plt.close(fig)


if __name__ == "__main__":
    main()
