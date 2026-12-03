"""Additional licensed task parsers. Downloads/checksums are handled by load()."""

import csv
import json
import random
import zipfile
from io import StringIO


def read(name, directory):
    if name == "goemotions":
        emotions = (directory / "emotions.txt").read_text().splitlines()

        def split(filename):
            rows = []
            with (directory / filename).open() as handle:
                for text, tags, _ in csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE):
                    # Canonical complete-set labels: an explicitly labeled powerset baseline.
                    output = json.dumps(
                        sorted(emotions[int(tag)] for tag in tags.split(",")), separators=(",", ":")
                    )
                    rows.append((text, output))
            outputs = {}
            for text, label in rows:
                outputs.setdefault(text, set()).add(label)
            return list(dict.fromkeys((x, y) for x, y in rows if len(outputs[x]) == 1))

        return split("train.tsv"), split("test.tsv")
    if name == "uci_products":
        with zipfile.ZipFile(directory / "source.zip") as archive:
            rows = csv.DictReader(
                StringIO(archive.read("pricerunner_aggregate.csv").decode("utf-8-sig"))
            )
            rows = [{k.strip(): v.strip() for k, v in r.items()} for r in rows]
        pairs = [(r["Product Title"], r["Category Label"]) for r in rows]
    else:
        raise ValueError(name)
    outputs = {}
    for text, label in pairs:
        outputs.setdefault(text, set()).add(label)
    pairs = list(dict.fromkeys((x, y) for x, y in pairs if len(outputs[x]) == 1))
    random.Random(2718).shuffle(pairs)
    cut = int(len(pairs) * 0.8)
    return pairs[:cut], pairs[cut:]
