"""Seeded Zipf traffic: exact/near repeats, boilerplate and optional time drift.

All labels are inherited from source data; augmentations are synthetic assumptions,
not independently re-annotated facts. No generated request text belongs in git.
"""

import random
from collections import Counter
from dataclasses import dataclass

from stepdown.normalize import normalize


@dataclass(frozen=True)
class Request:
    text: str
    label: str
    phase: int
    source: str


def stream(
    pairs,
    count,
    *,
    seed=0,
    repeat_rate=0.2,
    near_fraction=0.5,
    zipf_exponent=1.1,
    drift=False,
    boilerplate=False,
):
    if count < 1 or not 0 <= repeat_rate <= 1 or not 0 <= near_fraction <= 1 or zipf_exponent < 0:
        raise ValueError("Invalid traffic parameters")
    rng = random.Random(seed)
    unique = list(dict.fromkeys(pairs))
    by_class = {}
    for text, label in unique:
        by_class.setdefault(label, []).append(text)
    labels = sorted(by_class)
    rng.shuffle(labels)
    if len(labels) < 2:
        raise ValueError("Need at least two classes")
    for pool in by_class.values():
        rng.shuffle(pool)
    rows = []
    for i in range(count):
        phase = int(i >= count // 2)
        if rows and rng.random() < repeat_rate:
            source = rng.choice(rows)
            text = source.text
            kind = "exact-repeat"
            if rng.random() < near_fraction:
                # Deterministic typo/casing/wrapper variants; no label word injection.
                mode = i % 3
                if mode == 0:
                    text = text.swapcase()
                elif mode == 1:
                    text = "Regarding order #" + str(10000 + i) + ": " + text
                elif len(text) > 4:
                    text = text[:2] + text[3:4] + text[2:3] + text[4:]
                kind = "near-repeat"
            rows.append(Request(text, source.label, phase, kind))
            continue
        active = labels[:-1] if drift and phase == 0 else labels
        available = [label for label in active if by_class[label]]
        if not available:
            raise ValueError("Source pool exhausted; reduce count or increase repeats")
        weights = [1 / (labels.index(label) + 1) ** zipf_exponent for label in available]
        if drift and phase:
            weights = list(reversed(weights))
        label = rng.choices(available, weights=weights, k=1)[0]
        text = by_class[label].pop()
        if boilerplate:
            text = f"Ticket {i + 10000}. Customer message: {text}. Please route this request."
        rows.append(Request(text, label, phase, "new"))
    return rows


def describe(rows):
    n = len(rows)
    kinds = Counter(row.source for row in rows)
    return dict(
        count=n,
        exact_repeat_events=kinds["exact-repeat"] / n,
        near_repeat_events=kinds["near-repeat"] / n,
        repeated_raw_fraction=1 - len({r.text for r in rows}) / n,
        repeated_normalized_fraction=1 - len({normalize(r.text) for r in rows}) / n,
        class_counts=dict(Counter(r.label for r in rows)),
    )
