"""Pinned, checksum-verified datasets; no network access in smoke mode."""

import csv
import hashlib
import json
import os
import random
import zipfile
from pathlib import Path
from urllib.request import urlopen

from stepdown.normalize import normalize

ROOT = Path(__file__).resolve().parents[2]


def load(name, seed=0, data_dir=None):
    """Return shuffled (train_pairs, test_pairs, sorted_label_set).

    Official test splits are preserved. Remove exact-normalized training inputs
    present in test; never deduplicate test using a learned representation.
    CLINC validation is unused, and train/test both include the official OOS rows.
    """
    if name == "smoke":
        train = [
            (f"{label} request reference {i}", label)
            for label in ("refund", "shipping", "bug")
            for i in range(900)
        ]
        test = [
            (f"{label} request case {i}", label)
            for label in ("refund", "shipping", "bug")
            for i in range(20)
        ]
    elif name == "support_bitext":
        raise ValueError(
            "Bitext skipped: pinned public file returned HTTP 401; no credentials used"
        )
    elif name == "ag_news":
        raise ValueError("AG News skipped: upstream dataset license is unknown; see LICENSES.md")
    elif name in {
        "banking77",
        "clinc150",
        "sms_spam",
        "uci_sentiment",
        "uci_products",
        "goemotions",
    }:
        directory = Path(data_dir or os.environ.get("STEPDOWN_DATA_DIR", ROOT / "data")) / name
        directory.mkdir(parents=True, exist_ok=True)
        for item in json.loads(Path(__file__).with_name("sources.json").read_text()):
            if item["dataset"] != name:
                continue
            path = directory / item["filename"]
            if not path.exists():
                with urlopen(item["url"], timeout=60) as response:
                    payload = response.read()
                if hashlib.sha256(payload).hexdigest() != item["sha256"]:
                    raise ValueError(f"Download checksum mismatch: {item['filename']}")
                path.write_bytes(payload)
            if hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
                raise ValueError(f"Cached dataset checksum mismatch: {path.name}")
        if name == "banking77":

            def read(split):
                with (directory / f"{split}.csv").open(newline="", encoding="utf-8") as handle:
                    return [(row["text"], row["category"]) for row in csv.DictReader(handle)]

            train, test = read("train"), read("test")
        elif name == "clinc150":
            source = json.loads((directory / "data_full.json").read_text())
            train = source["train"] + source["oos_train"]
            test = source["test"] + source["oos_test"]
            train, test = [tuple(p) for p in train], [tuple(p) for p in test]
        elif name in {"uci_products", "goemotions"}:
            from .extra import read

            train, test = read(name, directory)
        else:
            with zipfile.ZipFile(directory / "source.zip") as archive:
                if name == "sms_spam":
                    lines = archive.read("SMSSpamCollection").decode("utf-8").splitlines()
                    pairs = [
                        (text, label) for label, text in (line.split("\t", 1) for line in lines)
                    ]
                else:
                    pairs = []
                    for source_name in ("amazon_cells", "imdb", "yelp"):
                        content = archive.read(
                            f"sentiment labelled sentences/{source_name}_labelled.txt"
                        ).decode("utf-8")
                        pending = []
                        for line in content.splitlines():
                            pending.append(line)
                            if "\t" in line and line.rsplit("\t", 1)[1] in {"0", "1"}:
                                text, label = "\n".join(pending).rsplit("\t", 1)
                                pairs.append((text, "positive" if label == "1" else "negative"))
                                pending = []
                        if pending:
                            raise ValueError("Incomplete UCI sentiment record")
            # No official split: a fixed shuffle independent of compile seeds.
            # Remove contradictory identical strings rather than fabricate teacher labels.
            outputs = {}
            for text, label in pairs:
                outputs.setdefault(text, set()).add(label)
            pairs = list(dict.fromkeys((x, y) for x, y in pairs if len(outputs[x]) == 1))
            random.Random(2718).shuffle(pairs)
            cut = int(len(pairs) * 0.8)
            train, test = pairs[:cut], pairs[cut:]
    else:
        raise ValueError(f"Unknown dataset: {name}")
    labels = sorted({y for _, y in train + test})
    test_keys = {normalize(x) for x, _ in test}
    train = [(x, y) for x, y in train if normalize(x) not in test_keys]
    random.Random(seed).shuffle(train)
    random.Random(seed + 1).shuffle(test)
    return train, test, labels
