"""Observe TRACER 0.3.3 fixed RNGs; vary public paired input order explicitly."""

import hashlib
import json
import random


def permutation(n, seed):
    order = list(range(n))
    random.Random(seed).shuffle(order)
    return order


def reorder(logged, vectors, seed, enabled):
    if not enabled:
        return logged, vectors
    order = permutation(len(logged), seed)
    return [logged[i] for i in order], vectors[order].copy()


def split_audit(logged, seed, cap, enabled):
    # Inspection only: fit still uses the unmodified public tracer.fit API.
    import numpy as np
    from tracer.fit.pipeline import _split_buffer, _subsample

    order = permutation(len(logged), seed) if enabled else list(range(len(logged)))
    labels = {label: i for i, label in enumerate(sorted({y for _, y in logged}))}
    ids = np.asarray(order, dtype=np.int64).reshape(-1, 1)
    y = np.asarray([labels[logged[i][1]] for i in order], dtype=int)
    selected, targets = _subsample(ids, y, cap)
    split = _split_buffer(selected, targets)
    result = {}
    for name in ("train", "val", "cal"):
        members = split["X_" + name].ravel().tolist()
        # Hash input identity rather than expose text; order and membership separately.
        identities = [hashlib.sha256(logged[i][0].encode()).hexdigest() for i in members]
        result[name] = dict(
            count=len(members),
            ordered_sha256=hashlib.sha256(json.dumps(identities).encode()).hexdigest(),
            membership_sha256=hashlib.sha256(json.dumps(sorted(identities)).encode()).hexdigest(),
        )
    return dict(
        requested_seed=seed,
        internal_rng_seed=42,
        seed_variation="paired-input-permutation" if enabled else "none (FitConfig.seed ignored)",
        partitions=result,
    )
