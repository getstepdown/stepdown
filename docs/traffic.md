# Synthetic production-like traffic

`benchmarks.traffic.stream` accepts labeled pairs and returns a seeded ordered
request stream. Classes get randomly assigned Zipf ranks with configurable
exponent. A repeat event samples an earlier request; `near_fraction` controls
whether it is copied exactly or receives casing, typo or order-number wrapper
changes. Optional generic ticket boilerplate adds no label words. Requested
repeat rate is a Bernoulli parameter; aggregate metadata records the realized
exact, near, raw-duplicate and normalized-duplicate fractions separately.

With drift enabled, one class is absent from the first half and appears in the
second, while class-frequency weights reverse. Repeated requests can still draw
from earlier history. New-source rows are consumed without replacement; pool
exhaustion raises instead of secretly increasing repetition. Thus a zero-repeat
stream has no repeated raw source pairs (source data may still contain different
strings that normalize identically).

Run `python -m benchmarks.repeat_study` for three seeds, rates 0/20/50/80%, with
and without temporal drift, all five baselines and lexical-only Stepdown. The
first 3,000 requests are logs and the last 1,000 are future evaluation. All labels
are inherited human labels: **dev only**. Near-duplicate labels are assumptions,
not newly verified annotations. The later stream can replay earlier requests;
this deliberately measures an exact table's intended workload and is not a
novel-text generalization test. Correlated replay and drift violate the simple
IID claim, so coverage gains cannot establish the compile-time theorem.

Only aggregate summaries may be committed. Generated input text, original data,
model vectors and per-example predictions remain local and ignored. These
streams do not replace a real prospect's logs.
