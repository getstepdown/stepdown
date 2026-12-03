#!/usr/bin/env python3
"""Quality first: 1,000 held-out labels and 2% repeat pairs; stop below 80%."""

import argparse
import json
import random
from pathlib import Path

from benchmarks.datasets import ROOT, load
from benchmarks.metrics import interval
from benchmarks.run import atomic_json
from benchmarks.teachers.local import LocalTeacher, default_model_dir


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset", choices=["banking77", "clinc150"], required=True)
    p.add_argument("--manifest", type=Path, default=ROOT / "benchmarks/teachers/qwen8b_model.json")
    p.add_argument("--model-dir", type=Path)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    _, test, labels = load(a.dataset)
    # Predeclared sample; no prompt/model setting search on these quality labels.
    selected = random.Random(904).sample(test, 1000)
    spec = json.loads(a.manifest.read_text())
    teacher = LocalTeacher(
        labels,
        a.model_dir or default_model_dir(ROOT, spec),
        ROOT / "data/teacher_cache/local",
        spec=spec,
    )
    output = teacher.label([x for x, _ in selected], labels)
    repeats = random.Random(905).sample([x for x, _ in selected], 20)
    first = teacher.label(repeats, labels, slot="quality-repeat-1")
    second = teacher.label(repeats, labels, slot="quality-repeat-2")
    correct = sum(y == truth for y, (_, truth) in zip(output, selected))
    report = dict(
        dataset=a.dataset,
        n_test=1000,
        correct=correct,
        accuracy=correct / 1000,
        accuracy_cp95=interval(correct, 1000),
        teacher_model=teacher.model_id,
        prompt_hash=teacher.prompt_hash,
        teacher_provenance=teacher.provenance(),
        repeat_pairs=20,
        repeat_disagreement=sum(x != y for x, y in zip(first, second)) / 20,
        quality_pass=correct >= 800,
        api_cost_usd=0,
        note=(
            "Predeclared constrained greedy classifier. Test sample selects whether to proceed; "
            "no prompt tuning. Greedy repeats are reproducibility, not sampling diversity."
        ),
    )
    a.out.parent.mkdir(parents=True, exist_ok=True)
    atomic_json(a.out, report)
    print(
        f"{teacher.model_id}: accuracy={correct}/1000; gate={report['quality_pass']}; API $0",
        flush=True,
    )
    return 0 if report["quality_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
