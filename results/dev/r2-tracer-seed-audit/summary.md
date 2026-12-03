# TRACER seed audit

Dev only, label-as-teacher; $0 API spend. Installed TRACER 0.3.3.

The real public tracer.fit smoke probe changed FitConfig.seed across 0/1/2.
The intercepted real fit_frontier calls received no seed keyword and returned
identical train/validation/calibration feature hashes. No classifiers were
trained in this plumbing probe: the documented skip list disabled candidates.
This is an actual API/split probe, not three independently fitted models.

Installed api.py passes max_fit_labels, min_coverage, log and skip, but not seed.
fit_frontier calls _subsample and _split_buffer without seed arguments; both
default to 42. Surrogate model RNGs use module SEED=42; acceptor/holdout RNGs
also use 42. Recording config.seed in config.json does not make it effective.

Using full cleaned Banking77 and CLINC150 and the installed splitting functions
at cap 8000, original stable input order gives one unique membership hash for
each partition across seed labels 0/1/2. Seeded permutations of paired inputs
and embeddings give THREE distinct membership hashes for each partition on
both datasets. See summary.json for all hashes and package source hashes.

Consequences: historical full-size IID repetitions are one effective split,
not three samples demonstrating stability. Their ±0.00% is not a robust
multi-seed finding; pooled accepted/error counts now count that split once.
Stress cases vary omitted classes using an outer seed, so their variation is
real even though the internal TRACER RNG remains fixed. Shared test sets never
become independent dataset draws merely by changing a seed.

The new profiles are named tracer-no-gbt-order-seeded and
tracer-no-gbt-order-seeded-tuned. They pass a Python-Random(seed) permutation
of trace/feature pairs to the unmodified public tracer.fit API. This varies the
membership selected by the internal fixed RNG; it does NOT repair or override
TRACER's internal RNG. Fixed model RNG42 and ordered/membership split hashes
are recorded per configuration. This is an explicit benchmark adaptation,
not an unmodified-default seed result. Embeddings are cached in stable order
before permutation; vectors move with their corresponding texts and labels.

Current-main Stepdown comparison reruns pin dc2acf02346d62e803d7d75ff403db31ae83cdf1,
which includes merged #37 (3211121890f788ebca2c2f9ec08d561b89050289).
Old core efdb948e23989278a58d52c8f9d0108d5a654018 results stay historical.
No source/core or installed TRACER code was patched.
