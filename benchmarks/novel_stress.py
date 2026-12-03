"""Per-seed novel-class diagnostics, with resumable missing-breakdown replay.

No provider calls. Raw Stepdown records remain private. Completed TRACER
unseen-class panels are entirely novel; subset-to-full needs explicit counting.
"""

import argparse
import hashlib
import json
import os
import statistics
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def atomic(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as handle:
        handle.write(json.dumps(value, indent=2) + "\n")
        temporary = Path(handle.name)
    temporary.replace(path)


def counts(records, novel_labels):
    novel = [r for r in records if r["truth"] in novel_labels]
    accepted = [r for r in novel if r["tier"] != "fallback"]
    wrong = sum(r["answer"] != r["truth"] for r in accepted)
    return dict(
        novel_count=len(novel),
        novel_accepted=len(accepted),
        novel_wrong=wrong,
        novel_coverage=len(accepted) / len(novel) if novel else None,
        novel_wrong_answer_rate=wrong / len(novel) if novel else None,
        novel_accepted_error=wrong / len(accepted) if accepted else None,
    )


def checkpoint_rows(root):
    rows = []
    for path in sorted(
        Path(
            os.getenv("STEPDOWN_TRACER_CHECKPOINT_ROOT", str(root / "data/r2/tracer-checkpoints"))
        ).glob("*/*.json")
    ):
        for row in json.loads(path.read_text()).get("rows", []):
            suffix = "tuned" if row["method"].endswith("-tuned") else "default"
            if (
                path.parent.name
                == f"{row['dataset']}-{row['method'].removesuffix('-tuned')}-{suffix}"
                and row["dataset"] in {"banking77", "clinc150"}
                and row["scenario"] in {"unseen-class", "subset-to-full"}
                and round(float(row["epsilon"]), 8) in {0.01, 0.03}
                and int(row["seed"]) in {0, 1, 2}
                and row["method"]
                in {
                    "tracer-no-gbt",
                    "tracer-no-gbt-tuned",
                    "tracer-no-gbt-order-seeded",
                    "tracer-no-gbt-order-seeded-tuned",
                }
            ):
                rows.append((path, row))
    return rows


def raw_records(root, row, scenario=None):
    scenario = scenario or row["scenario"]
    name = f"{scenario}-{row['size']}-{float(row['epsilon'])}-{row['seed']}-stepdown.jsonl"
    paths = sorted(
        (root / "data/r2").glob(f"*/private-raw/r2-overnight-b-{row['dataset']}-stepdown/{name}")
    )
    if os.getenv("STEPDOWN_COMPARISON_RAW_ROOT"):
        paths = sorted(
            Path(os.environ["STEPDOWN_COMPARISON_RAW_ROOT"]).glob(
                f"*{row['dataset']}-stepdown/{name}"
            )
        )
    if not paths:
        return None
    return [json.loads(line) for line in paths[-1].read_text().splitlines()]


def sidecar(root, path):
    return root / "data/r2/novel-stress" / path.parent.name / path.name


def from_unseen(row):
    accepted = int(row["n_cheap"])
    n = int(row["n_test"])
    wrong = round(float(row["cheap_disagreement"]) * accepted) if accepted else 0
    return dict(
        novel_count=n,
        novel_accepted=accepted,
        novel_wrong=wrong,
        novel_coverage=accepted / n,
        novel_wrong_answer_rate=wrong / n,
        novel_accepted_error=wrong / accepted if accepted else None,
    )


def pct(value):
    return "undefined" if value is None else f"{100 * value:.2f}%"


def update(root=ROOT):
    root = Path(root)
    details = []
    for path, row in checkpoint_rows(root):
        original = raw_records(root, row, "unseen-class")
        novel_labels = {r["truth"] for r in original} if original is not None else None
        raw = raw_records(root, row)
        sd = counts(raw, novel_labels) if raw is not None and novel_labels is not None else None
        if raw is not None:
            for record in raw:
                if any(record[k] != row[k] for k in ("machine", "cpu", "gpu")):
                    raise ValueError("Novel comparison cannot mix physical machines")
        trace = None
        replay_metadata = None
        origin = "pending explicit novel-input measurement"
        if row.get("novel_metrics") is not None:
            trace = row["novel_metrics"]
            origin = "original per-input counts; paired input-order seed; internal RNG42"
        elif row["scenario"] == "unseen-class":
            trace = from_unseen(row)
            origin = "original checkpoint; entire test panel is novel"
        elif int(row["n_cheap"]) == 0 and sd is not None:
            trace = dict(
                novel_count=sd["novel_count"],
                novel_accepted=0,
                novel_wrong=0,
                novel_coverage=0,
                novel_wrong_answer_rate=0,
                novel_accepted_error=None,
            )
            origin = "original checkpoint; zero local answers in the entire mixed panel"
        elif sidecar(root, path).exists():
            saved = json.loads(sidecar(root, path).read_text())
            actual = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
            if saved["original_row_sha256"] != actual:
                raise ValueError("Novel replay source checkpoint changed")
            trace = saved["novel_metrics"]
            replay_metadata = {
                k: saved[k]
                for k in (
                    "hardware",
                    "onnxruntime_providers",
                    "wall_seconds",
                    "selected_cap",
                    "source_sha256",
                    "encoder_sha256",
                    "original_row_sha256",
                    "original_aggregates_reproduced",
                )
            }
            origin = "15-thread replay; full-panel aggregates " + (
                "reproduced" if saved["original_aggregates_reproduced"] else "DIFFERED"
            )
        if trace is not None and sd is not None and trace["novel_count"] != sd["novel_count"]:
            raise ValueError("Novel comparison denominators differ")
        details.append(
            dict(
                dataset=row["dataset"],
                scenario=row["scenario"],
                seed=int(row["seed"]),
                epsilon=float(row["epsilon"]),
                parity_target=1 - float(row["epsilon"]),
                profile=row["method"],
                logged_size=int(row["size"]),
                tracer=trace,
                stepdown=sd,
                measurement=origin,
                machine=row["machine"],
                cpu=row["cpu"],
                gpu=row["gpu"],
                onnxruntime_provider=row["onnxruntime_provider"],
                tracer_original_thread_count=row.get("thread_count"),
                replay_metadata=replay_metadata,
            )
        )
    lines = [
        "# Novel-class failures: TRACER versus Stepdown",
        "",
        "**Dev only, label-as-teacher; $0 API spend. "
        "Shift diagnostics, not a calibration guarantee.**",
        "",
        "Novel means a ground-truth class omitted from that seed's training logs.",
        "Coverage = local answers / novel inputs. Wrong-answer rate = wrong local answers /",
        "all novel inputs. Conditional error = wrong local answers / accepted novel inputs;",
        "it is undefined at zero acceptance. Fallback answers use the dataset-label teacher.",
        "TRACER parity .99/.97 matches Stepdown epsilon 1%/3%; alpha=.1 versus delta=.05 differs.",
        "Both stress cases are first-class panels. Subset-to-full denominators below contain",
        "only novel inputs, not the full mixed test set. The novel classes vary by seed.",
        "Missing measurements remain pending. "
        "No novel breakdown is inferred from mixed-set coverage.",
        "Replay rows are measured from a new seeded fit using the original training-selected cap;",
        "Matching full-panel aggregates cannot establish identity "
        "of the original per-input decisions.",
        "",
    ]
    for hardware in sorted(
        {(r["machine"], r["cpu"], r["gpu"], r["onnxruntime_provider"]) for r in details}
    ):
        lines += [f"Machine / CPU / GPU / provider: {'; '.join(hardware)}.", ""]
    panels = []
    for dataset in ("banking77", "clinc150"):
        for scenario in ("unseen-class", "subset-to-full"):
            lines += [
                f"## {dataset}: {scenario}",
                "",
                "| Profile | Error target / parity | Seed | Novel n | TRACER local / wrong | "
                "TRACER coverage | TRACER wrong-answer rate | TRACER conditional error | "
                "Stepdown local / wrong | Stepdown coverage | Stepdown wrong-answer rate | "
                "Stepdown conditional error | Measurement |",
                "|---|---|---:|---:|---|---|---|---|---|---|---|---|---|",
            ]
            for profile in (
                ("tracer-no-gbt-order-seeded", "tracer-no-gbt-order-seeded-tuned")
                if os.getenv("STEPDOWN_SEEDED_COMPARISON")
                else ("tracer-no-gbt", "tracer-no-gbt-tuned")
            ):
                for eps in (0.01, 0.03):
                    group = [
                        r
                        for r in details
                        if (r["dataset"], r["scenario"], r["profile"], r["epsilon"])
                        == (dataset, scenario, profile, eps)
                    ]
                    ready = [
                        r for r in group if r["tracer"] is not None and r["stepdown"] is not None
                    ]
                    panels.append(
                        dict(
                            dataset=dataset,
                            scenario=scenario,
                            profile=profile,
                            epsilon=eps,
                            paired_seeds=sorted(r["seed"] for r in ready),
                            complete=len(ready) >= 3,
                        )
                    )
                    by_seed = {r["seed"]: r for r in group}
                    for seed in (0, 1, 2):
                        item = by_seed.get(seed)
                        t = item["tracer"] if item else None
                        s = item["stepdown"] if item else None

                        def cells(value):
                            if value is None:
                                return "pending | pending | pending | pending"
                            return (
                                f"{value['novel_accepted']} / {value['novel_wrong']} | "
                                f"{pct(value['novel_coverage'])} | "
                                f"{pct(value['novel_wrong_answer_rate'])} | "
                                f"{pct(value['novel_accepted_error'])}"
                            )

                        n = (t or s or {}).get("novel_count", "pending")
                        lines.append(
                            f"| {profile} | {eps:.0%} / {1 - eps:.2f} | {seed} | {n} | "
                            f"{cells(t)} | {cells(s)} | "
                            f"{item['measurement'] if item else 'pending checkpoint'} |"
                        )
                    if len(ready) >= 3:
                        tv = [r["tracer"]["novel_coverage"] for r in ready]
                        sv = [r["stepdown"]["novel_coverage"] for r in ready]
                        lines += [
                            "",
                            f"{profile}, target {eps:.0%}, paired seeds 0/1/2: novel coverage "
                            f"TRACER {100 * statistics.mean(tv):.2f}% "
                            f"± {100 * statistics.stdev(tv):.2f}%; "
                            f"Stepdown {100 * statistics.mean(sv):.2f}% "
                            f"± {100 * statistics.stdev(sv):.2f}%.",
                            "",
                        ]
            lines.append("")
    output = (
        Path(os.getenv("STEPDOWN_COMPARISON_OUTPUT", str(root / "results/r2-vs-tracer")))
        / "novel-class.json"
    )
    atomic(
        output,
        dict(
            panels=panels,
            per_seed=details,
            api_cost_usd=0,
            teacher="dataset-labels-dev-only",
            core_commit=os.getenv("STEPDOWN_CORE_COMMIT", "historical"),
            source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            complete=all(p["complete"] for p in panels),
        ),
    )
    with tempfile.NamedTemporaryFile(mode="w", dir=output.parent, delete=False) as handle:
        handle.write("\n".join(lines).rstrip() + "\n")
        temporary = Path(handle.name)
    temporary.replace(output.with_suffix(".md"))
    return details


def status(message):
    print(message, flush=True)
    if os.getenv("STEPDOWN_NOVEL_STATUS"):
        with Path(os.environ["STEPDOWN_NOVEL_STATUS"]).open("a") as handle:
            handle.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + message + "\n")


def backfill(root, encoder_path, cache):
    import tracer

    from benchmarks.competitors.tracer.run import fit, fit_progress
    from benchmarks.datasets import load
    from benchmarks.hardware import machine
    from benchmarks.run import scenarios
    from stepdown.normalize import normalize
    from stepdown.tiers.embedding import LocalEncoder

    hardware = machine()
    assert all(v == "15" for v in hardware["threads"].values())
    data = {}
    for path, row in checkpoint_rows(root):
        if row["scenario"] != "subset-to-full":
            continue
        if int(row["n_cheap"]) == 0:
            continue
        destination = sidecar(root, path)
        fingerprint = hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()
        if destination.exists():
            if json.loads(destination.read_text())["original_row_sha256"] != fingerprint:
                raise ValueError("Novel replay source checkpoint changed")
            continue
        started = time.monotonic()
        status(f"CURRENT: replay {path.parent.name}/{path.name}, 15 threads, --resume")
        dataset = row["dataset"]
        if dataset not in data:
            train, test, labels = load(dataset)
            encoder = LocalEncoder(encoder_path, cache=cache)
            encoder.prepare([normalize(t) for t, _ in train])
            vectors = encoder.encode([normalize(t) for t, _ in train])
            encoder.finish()
            data[dataset] = (
                train,
                test,
                labels,
                encoder,
                vectors,
                {t: i for i, (t, _) in enumerate(train)},
            )
        train, test, labels, encoder, vectors, index = data[dataset]
        pool = next(
            pool
            for case, pool, _ in scenarios(train, test, labels, int(row["seed"]), dataset)
            if case == "subset-to-full"
        )
        logged = pool[: int(row["size"])]
        novel_labels = set(labels) - {label for _, label in logged}
        records = []
        with tempfile.TemporaryDirectory(prefix="novel-replay-", dir=root / "data/r2") as scratch:
            with fit_progress(f"novel replay {path.parent.name}/{path.name}"):
                result = fit(
                    logged,
                    vectors[[index[t] for t, _ in logged]],
                    Path(scratch),
                    float(row["parity_target"]),
                    int(row["seed"]),
                    int(row["max_fit_labels"]),
                    ("gbt",),
                    True,
                )
            embedder = tracer.Embedder.from_callable(
                lambda texts: encoder.encode([normalize(t) for t in texts])
            )
            router = (
                tracer.load_router(Path(scratch) / "artifact", embedder=embedder)
                if result.manifest.selected_method
                else None
            )
            for text, truth in test:
                pred = router.predict(text) if router else {"decision": "deferred", "label": None}
                local = pred["decision"] == "handled"
                records.append(
                    dict(
                        truth=truth,
                        answer=pred["label"] if local else truth,
                        tier="model" if local else "fallback",
                    )
                )
        accepted = [r for r in records if r["tier"] != "fallback"]
        wrong = sum(r["answer"] != r["truth"] for r in accepted)
        original_wrong = (
            round(float(row["cheap_disagreement"]) * int(row["n_cheap"])) if row["n_cheap"] else 0
        )
        reproduced = (
            len(accepted) == int(row["n_cheap"])
            and wrong == original_wrong
            and result.manifest.selected_method == row["selected_method"]
        )
        atomic(
            destination,
            dict(
                original_row_sha256=fingerprint,
                novel_metrics=counts(records, novel_labels),
                original_aggregates_reproduced=reproduced,
                replay_full_accepted=len(accepted),
                replay_full_wrong=wrong,
                hardware=hardware,
                onnxruntime_providers=encoder._session.get_providers(),
                original_checkpoint=str(path),
                profile=row["method"],
                selected_cap=row["max_fit_labels"],
                wall_seconds=time.monotonic() - started,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                encoder_sha256={
                    name: hashlib.sha256((encoder_path / name).read_bytes()).hexdigest()
                    for name in ("model.onnx", "tokenizer.json")
                },
                api_cost_usd=0,
                measurement="15-thread seeded replay; original per-input predictions unavailable",
            ),
        )
        update(root)
        status(
            f"Completed novel breakdown {path.parent.name}/{path.name}; "
            f"aggregates reproduced={reproduced}",
        )


def follow(pid, root):
    """macOS kernel events, no periodic polling while waiting."""
    import select

    queue = select.kqueue()
    descriptors = {}
    try:
        queue.control(
            [
                select.kevent(
                    pid,
                    filter=select.KQ_FILTER_PROC,
                    flags=select.KQ_EV_ADD | select.KQ_EV_ONESHOT,
                    fflags=select.KQ_NOTE_EXIT,
                )
            ],
            0,
            0,
        )
    except ProcessLookupError:
        queue.close()
        return

    def register():
        base = root / "data/r2"
        paths = {base, base / "tracer-checkpoints"}
        paths.update((base / "tracer-checkpoints").glob("*"))
        for directory in paths:
            if directory.is_dir() and directory not in descriptors:
                fd = os.open(directory, os.O_RDONLY)
                descriptors[directory] = fd
                queue.control(
                    [
                        select.kevent(
                            fd,
                            filter=select.KQ_FILTER_VNODE,
                            flags=select.KQ_EV_ADD | select.KQ_EV_CLEAR,
                            fflags=select.KQ_NOTE_WRITE,
                        )
                    ],
                    0,
                    0,
                )

    try:
        register()
        update(root)
        status(
            f"WAITING: kernel exit event for queue PID {pid}; "
            "reports update on checkpoint events. No polling."
        )
        while True:
            events = queue.control(None, 64, None)
            register()
            update(root)
            if any(e.filter == select.KQ_FILTER_PROC for e in events):
                break
    finally:
        queue.close()
        for fd in descriptors.values():
            os.close(fd)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--follow-pid", type=int)
    p.add_argument("--backfill", action="store_true")
    p.add_argument("--resume", action="store_true", required=True)
    p.add_argument("--encoder", type=Path)
    p.add_argument("--cache", type=Path)
    a = p.parse_args()
    for key in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY", "TRACER_CLOUD_KEY"):
        os.environ.pop(key, None)
    if a.follow_pid:
        follow(a.follow_pid, a.root)
    if a.backfill:
        backfill(a.root, a.encoder, a.cache)
    update(a.root)
    status(
        "FINISHED: novel stress diagnostics updated; "
        "consult panel completeness in novel-class.json."
    )


if __name__ == "__main__":
    main()
