"""Scoring exclusions: unsupported task shapes are not zero-coverage outcomes."""

import math
import random


def unseen_partition(train, labels, seed):
    shuffled = list(labels)
    random.Random(seed + 100).shuffle(shuffled)
    held = set(shuffled[: max(1, math.ceil(len(labels) * 0.2))])
    restricted = [pair for pair in train if pair[1] not in held]
    retained = len({label for _, label in restricted})
    return restricted, held, retained


def exclusion(dataset, scenario, retained_training_classes=None):
    if dataset == "goemotions":
        return "multi-label not supported yet"
    if (
        scenario == "unseen-class"
        and retained_training_classes is not None
        and int(retained_training_classes) < 2
    ):
        return "N/A: fewer than two training classes remain after withholding classes"
    return None


def excluded_metadata(train, labels, seeds=(0, 1, 2)):
    """Describe skipped holdouts using actual training data, including missing labels."""
    result = []
    for seed in seeds:
        _, held, retained = unseen_partition(train, labels, seed)
        if retained >= 2:
            continue
        result.append(
            dict(
                scenario="unseen-class",
                seed=seed,
                status="N/A",
                held_out_classes=sorted(held),
                retained_training_classes=retained,
                reason=exclusion(None, "unseen-class", retained),
            )
        )
    same = len({tuple(r["held_out_classes"]) for r in result}) == 1
    for row in result:
        row["same_class_held_out_across_seeds"] = same
    return result


def row_exclusion(row, dataset=None, scenario_exclusions=()):
    """Old reports may store the count in per-seed metadata instead of each row."""
    retained = row.get("retained_training_classes")
    if retained in (None, ""):
        retained = next(
            (
                item.get("retained_training_classes")
                for item in scenario_exclusions
                if item["scenario"] == row["scenario"] and int(item["seed"]) == int(row["seed"])
            ),
            None,
        )
    return exclusion(row.get("dataset", dataset), row["scenario"], retained)


def scored(rows, dataset=None, scenario_exclusions=()):
    return [r for r in rows if not row_exclusion(r, dataset, scenario_exclusions)]
