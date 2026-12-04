# The guarantee

**In one sentence:** if future requests look like your logs, then among the
requests Stepdown answers locally, the share that disagree with your LLM is at
most your budget, with the confidence you chose (95% by default).

It is a statement about **agreement with your LLM**, not about correctness, and
it rests on three parts.

## 1. Clopper–Pearson: a bound you can trust from a finite sample

A route is tested on held-out requests it never trained on. Say it answers *n*
of them and disagrees with the LLM on *e*. The Clopper–Pearson upper bound is the
largest disagreement rate that could still plausibly produce so few mistakes.
It is exact for a binomial count, and conservative.

How much data that takes: with **no** mistakes, the bound is 1 − δ^(1/n). To
reach 1% at 95% confidence you need **299** accepted held-out requests with zero
disagreements, and more if there are any. That is why small logs certify nothing:
with 1,000 logged calls Stepdown certified nothing on Banking77 or CLINC150 ([Results](results.md#how-much-data-you-need)).

## 2. Learn-then-Test: choosing a threshold without cheating

Every gate has thresholds (how confident, how familiar). Trying many thresholds
and keeping the best-looking bound would quietly overstate the guarantee.
Stepdown follows [Learn-then-Test](https://arxiv.org/abs/2110.01052)
(Angelopoulos et al.) with fixed-sequence testing:

1. Order the candidate thresholds using the **training** data only.
2. Test them on the held-out data in that order.
3. Stop at the first one that fails. Keep the last one that passed.

Because the order is fixed before any held-out answer is seen, the 95%
confidence holds for the threshold that is finally chosen.

## 3. The novelty gate: sending unfamiliar requests back

A confident classifier can still be confidently wrong about something it has
never seen. The novelty gate measures how far a request is from logged examples
of the label the classifier predicts, and turns that into a conformal p-value.
Requests that look unlike anything logged go to the LLM.

This is a filter, not a proof. On Banking77 and CLINC150, requests from
categories missing from the logs went back to the LLM ≥95% of the time from about
10k logs (99% at a 3% budget on Banking77). On a products dataset, 3 of 20
held-out category pairs fell to 92–94%. See [Limitations](limitations.md).

## What is not covered

* **Ground truth.** If your LLM is wrong, local answers copy the mistake.
* **Shift.** New categories, new wording or a new model version are outside the
  compile-time bound. The [monitor](monitoring.md) is the operational answer.
* **Correlated traffic.** The bound assumes independent requests. Retries and
  sessions weaken that.

---

## Technical statement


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
