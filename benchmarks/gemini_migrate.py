"""Explicit cache-preserving replan after the user's free-tier retry/batch change."""

import argparse
import json
import shutil
import sqlite3
from pathlib import Path

from benchmarks.datasets import load
from benchmarks.teachers.gemini import GeminiTeacher, digest


def migrate(old, new, probes, data_dir, batch_size=100, train_limit=None, test_limit=None):
    old, new = Path(old), Path(new)
    if (new / "manifest.json").exists():
        raise ValueError("Migration target already has a study; resume it rather than remigrate")
    new.mkdir(parents=True, exist_ok=True, mode=0o700)
    shutil.copyfile(old / "free-confirmation.json", new / "free-confirmation.json")
    (new / "free-confirmation.json").chmod(0o600)
    report = dict(
        batch_size=batch_size,
        training_scope=train_limit or "full",
        test_scope=test_limit or "full",
        datasets={},
    )
    for name in ("banking77", "clinc150"):
        directory = new / name
        directory.mkdir(mode=0o700, exist_ok=True)
        source = sqlite3.connect(old / name / "journal.sqlite3")
        target = sqlite3.connect(directory / "journal.sqlite3")
        source.backup(target)
        before = dict(source.execute("SELECT input_hash,label FROM answers"))
        source.close()
        target.close()
        train, test, labels = load(name, data_dir=data_dir)
        if train_limit:
            train = train[:train_limit]
        if test_limit:
            test = test[:test_limit]
        t = GeminiTeacher(labels, directory, model_id="gemini-3.5-flash-lite")
        if t.get("blocked"):
            raise ValueError("Do not migrate past a billing, permission or fatal stop")
        # Retain every old request/response, including the ambiguous request.
        # Superseded pending groups are replaced with larger groups of UNCACHED inputs.
        with t.db:
            t.db.execute("UPDATE requests SET state='superseded' WHERE state!='done'")
            t.db.execute("DELETE FROM meta WHERE key LIKE 'plan_%'")
        extra = 0
        probe_path = Path(probes) / name / "journal.sqlite3"
        if probe_path.exists():
            p = sqlite3.connect(probe_path)
            identity = json.loads(
                p.execute("SELECT value FROM meta WHERE key='identity'").fetchone()[0]
            )
            if identity != t.get("identity"):
                raise ValueError("Cannot import answers from another model/prompt protocol")
            old_version = t.get("model_version")
            version = p.execute("SELECT value FROM meta WHERE key='model_version'").fetchone()
            version = json.loads(version[0]) if version else None
            if old_version and version and old_version != version:
                raise ValueError("Probe model revision changed; cannot mix teacher outputs")
            with t.db:
                for row in p.execute("SELECT * FROM requests WHERE state='done'"):
                    t.db.execute("INSERT OR IGNORE INTO requests VALUES (?,?,?,?,?,?,?,?,?)", row)
                for row in p.execute("SELECT request_id,code,body,received_at FROM responses"):
                    duplicate = t.db.execute(
                        "SELECT 1 FROM responses WHERE request_id=? AND code=? AND body=? "
                        "AND received_at=?",
                        row,
                    ).fetchone()
                    if not duplicate:
                        t.db.execute(
                            "INSERT INTO responses(request_id,code,body,received_at) "
                            "VALUES (?,?,?,?)",
                            row,
                        )
                for row in p.execute("SELECT * FROM answers"):
                    existing = t.db.execute(
                        "SELECT label FROM answers WHERE input_hash=?", (row[0],)
                    ).fetchone()
                    if existing and existing[0] != row[1]:
                        raise ValueError(
                            "Cached answers disagree; do not overwrite the first answer"
                        )
                    t.db.execute("INSERT OR IGNORE INTO answers VALUES (?,?,?)", row)
                    extra += existing is None
                if version:
                    t.set("model_version", version)
                window = p.execute("SELECT value FROM meta WHERE key='next_request_at'").fetchone()
                if window:
                    t.set(
                        "next_request_at", max(t.get("next_request_at", 0), json.loads(window[0]))
                    )
            p.close()
        t.plan([x for x, _ in train], batch_size, partition="train")
        t.plan([x for x, _ in test], batch_size, partition="test")
        after = dict(t.db.execute("SELECT input_hash,label FROM answers"))
        if any(after.get(key) != value for key, value in before.items()):
            raise ValueError("Migration lost or changed a cached answer")
        report["datasets"][name] = dict(
            original_cached=len(before),
            imported_probe_labels=extra,
            now_cached=len(after),
            preserved_cache_sha256=digest(before),
            remaining_requests=t.db.execute(
                "SELECT COUNT(*) FROM requests WHERE state='pending'"
            ).fetchone()[0],
        )
        t.close()
    (new / "migration.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def choose_scope(state, data_dir, daily_limit, batch_size=100):
    """Keep full tests where possible; only downsample tests at very small quotas."""
    import math

    for train_limit, test_limit in (
        (5000, None),
        (4000, None),
        (3000, None),
        (2000, 1000),
        (1000, 500),
    ):
        requests = 0
        for name in ("banking77", "clinc150"):
            train, test, _ = load(name, data_dir=data_dir)
            db = sqlite3.connect(Path(state) / name / "journal.sqlite3")
            cached = {r[0] for r in db.execute("SELECT input_hash FROM answers")}
            db.close()
            for pairs in (train[:train_limit], test[:test_limit] if test_limit else test):
                missing = {digest(x) for x, _ in pairs} - cached
                requests += math.ceil(len(missing) / batch_size)
        if requests <= 3 * daily_limit:
            return dict(
                train_limit=train_limit,
                test_limit=test_limit,
                remaining_requests=requests,
                observed_daily_limit=daily_limit,
            )
    return dict(
        train_limit=1000,
        test_limit=500,
        remaining_requests=requests,
        observed_daily_limit=daily_limit,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old", type=Path, required=True)
    parser.add_argument("--new", type=Path, required=True)
    parser.add_argument("--probes", type=Path, required=True)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--train-limit", type=int)
    parser.add_argument("--test-limit", type=int)
    args = parser.parse_args()
    print(
        json.dumps(
            migrate(
                args.old,
                args.new,
                args.probes,
                args.data_dir,
                args.batch_size,
                args.train_limit,
                args.test_limit,
            ),
            indent=2,
        )
    )
