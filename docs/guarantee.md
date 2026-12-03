# What the error budget means

The intended promise is about **agreement with the teacher on the accepted cheap
path**. If future inputs follow the same distribution as the representative logs,
then over calibration samples the procedure selects a cheap path whose
population conditional disagreement is at most epsilon, with confidence at least
`1-delta`. The implementation certifies independent **requests**. Training
and certification use disjoint request positions. Some gates also reserve a
separate novelty reference. Dense embedding gates rank class-normalized
leave-one-out distances from training, leaving every held-out request available
for certification. Repeated texts retain their frequency. Seed and input log
order determine the split.
It does not promise that each individual answer is correct.

For a fixed gate, let `n` be accepted calibration examples and `e` disagreements.
The one-sided Clopper–Pearson upper confidence bound is

```text
U(e,n;δ) = BetaInverseCDF(1-δ; e+1, n-e),  0 ≤ e < n
U(n,n;δ) = 1
n = 0: no conditional-error estimate; abstain
```

With no errors the bound is `1 - δ^(1/n)`. At epsilon `0.01` and delta `0.05`,
299 accepted independent calibration examples are required. This is a worked
mathematical calculation, not a benchmark result. It explains why small logs may
have too little calibration support for useful coverage.

Threshold selection is itself a statistical decision. Trying many gates and
reporting the smallest uncorrected bound invalidates the confidence level.
[Learn then Test (Angelopoulos et al.)](https://arxiv.org/abs/2110.01052) frames
risk control as multiple testing. For the fixed-sequence design, learn/order gates using train data only, fix the starting rule before
examining calibration errors, then test in that order and stop at the first
failure. Do not skip failures and resume searching. Each candidate needs a valid
risk test under the stated sampling assumptions. Tier composition and novelty
calibration also require review; per-tier bounds do not automatically certify an
adaptively selected cascade.

For novelty distance `d(x)` (larger means less familiar), a typical conformal
p-value is `(1 + count(d_cal >= d(x))) / (m+1)`. Its validity needs exchangeable
reference/calibration/query scores and a score construction independent of the
calibration labels. Ties are conservatively counted. Selecting novelty thresholds
jointly with confidence thresholds must be included in risk calibration.
Training-derived novelty ranks are a familiarity heuristic. The independent
disagreement test certifies the resulting gate.

The compile-time bound does **not** cover distribution shift, adversarial inputs,
or the teacher's errors against ground truth. Repeated texts may occur across request-level splits, as in production.
Correlated retries or sessions weaken the independence assumption. Official
benchmark train/test overlap is separately removed with the core normalizer. Changing the model, prompt, labels or normalization can
change the target behavior and calls for new logs and calibration.

Held-out test error is a finite-sample estimate. We report its UCB, observed
across-seed exceedance of epsilon and sample counts. A test estimate above epsilon
is not proof that population risk exceeded epsilon, and an estimate below epsilon
is not proof that it did not. Reusing one test set and overlapping logs makes
seed outcomes dependent. A descriptive binomial interval over those seeds does
not establish the promised failure probability. Report more independent trials
and a justified population-risk audit before claiming bound-violation rate ≤delta.

Shadow monitoring is an operational response to drift, not an extension of this
compile-time theorem. Repeated fixed-window Clopper–Pearson checks are not
anytime-valid; use a sequentially valid method for an indefinite confidence claim.

> **What we promise:** same-distribution conditional disagreement with the teacher,
> with the calibration confidence and assumptions stated above.
> **What we do not promise:** ground-truth correctness, shift protection, or an
> error-free answer on every request.

With embeddings enabled, frozen local BGE features and lexical scores feed a
class-aware novelty gate. Train-only out-of-fold projections select a start
candidate and truncate the semantic sequence when planned power first falls below
0.2. Certification still stops at the first failed test; this training-derived
screen does not permit skipping certification failures. Multiple tier/sequence
confidence allocations are controlled in the compiler, not inferred by adding
observed test errors. Monitoring uses lower-bound breach evidence on disjoint
windows, with an allowance spent across looks; it cannot make shift covered by
the compile-time promise. See [monitoring](monitoring.md).
