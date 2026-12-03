# Benchmark stages b and c on `main` dc2acf0: verification and stress triage

Reviewed 2026-11-25. Sources: the benchmark run's `outputs/` (STATUS, OVERNIGHT_SUMMARY, TRACER_COMPARISON, NOVEL_CLASS_COMPARISON), its raw checkpoints and per-request records, and the benchmark source at dc2acf0.
My scripts are in `reviews/sim/stagebc/`. All runs were $0, dev only, with the label as teacher.

## TL;DR
1. **Stage b holds up.** I reproduced every TRACER number in the report from the raw checkpoints, and the three seeds use genuinely different training splits. **CLINC150: TRACER is over target on 3/3 seeds at both 1% and 3%.** About two-thirds of TRACER's errors are the 18% OOS rows (a known prior shift). **On in-scope rows alone, TRACER is still over target on 2/3 seeds at 1% (1.40%, 1.30%, 0.71%) and 3/3 at 3% (4.19%, 3.94%, 3.04%).** I refit all 6 configurations: 5 of 6 match the checkpoints exactly, and the 6th (1%, seed 2) accepts 3,626 vs 3,627, with 72 errors in both (see the correction under §1.3). Stepdown in-scope is 0.50–0.60% on all 6.
2. **Stage c "unseen-class ~40–50%" is mostly one real bug plus one broken test.**
   - **Bug (core, blocker for any "safe on new categories" claim):** the **code tier (n-gram rules) bypasses the novelty gate.** Every wrong local answer on uci_products seed 0 and on sms_spam/uci_sentiment at ≥3k logs came from `tier=code`, and none came from the model tier.
   - **Broken test (benchmarks):** for 2-class datasets, `unseen-class` holds out one of the two classes, so the logs contain **a single label**. No log-only method can know the other class exists. Those rows should be N/A, not failures. Stepdown should still refuse to compile a one-label step (core, should-fix).
3. **Banking77/CLINC150 near-misses at 3k logs (93.9% / 94.0% vs 95%)** are a method limit, not a bug. Each is 1 seed of 3, at ε=3% only, from the model tier. Every size ≥ full passes. Document "≥95% from ~10k logs; ~94% at 3k".
4. **GoEmotions was run as a label powerset** (740 exact tag-sets, 618 in train). That is a benchmark-design flaw, but **not what forces 0%**: even the top-confidence (≥0.9) answers on single-tag rows are 5.4% wrong (18/336). The cause is label noise. Treat GoEmotions as "multi-label not supported yet", and stop counting it in the matrix.

## 1. Stage b: seeded TRACER comparison

### 1.1 Reproduction
I recomputed coverage, accepted error and pooled counts from `tracer-checkpoints/*/iid-*.json`. They match `TRACER_COMPARISON.md` exactly (e.g. CLINC 1% default 388/11891, per-seed 4.36% / 3.27% / 1.99%; at 3%, 1359/14366, per-seed 10.35% / 9.48% / 8.51%).
Train-membership hashes differ per seed (CLINC `9ce066b2`/`432c2e61`/`2318017d`), so the order-seeding fix works and these are three effective splits, unlike the historical runs.

### 1.2 Fairness checks
| Check | Result |
|---|---|
| TRACER version | 0.3.3 from PyPI (pinned; runner refuses others). **Not** GitHub `main`, which adds a valid CP bound. Say "TRACER 0.3.3" in every external claim. |
| Fit cap 8,000 rows | TRACER's own default (`config.py:27 max_fit_labels = 8_000`), so it's fair. The tuned profile only chooses 4k vs 8k, never "all". A cap=all CLINC run would close the last "you handicapped it" objection. |
| `skip_candidates=('gbt',)` | Documented TRACER option; the GBT fit hung for >160 CPU-min. Seed-0 default vs no-GBT matched exactly (57.89%, 13/1783). OK. |
| Confidence | TRACER α=0.10 hard-coded, Stepdown δ=0.05. Disclosed. It slightly favours TRACER on coverage. |
| Same test set / pools | Yes. Same outer pools, same test, same embeddings (bge-small, same normalization). |

### 1.3 Is CLINC's TRACER exceedance just the OOS-prior shift?
CLINC's official test is 18% OOS (1000/5500) against 0.7% in train, which is a real prior shift. The benchmarks report flagged this correctly. I re-fit TRACER with the benchmark run's exact profile and split the accepted errors:

| Target | Seed | TRACER accepted error (all) | from OOS rows | **in-scope only** | Stepdown in-scope |
|---|---|---|---|---|---|
| 1% | 0 | 182/4172 = 4.36% | 127 of 249 OOS accepted | **55/3923 = 1.40%** ❌ | 11/2208 = 0.50% |
| 1% | 1 | 134/4092 = 3.27% | 83 of 172 | **51/3920 = 1.30%** ❌ | 13/2177 = 0.60% |
| 1% | 2 | 72/3626 = 1.99% | 47 of 122 | **25/3504 = 0.71%** ✅ | 13/2247 = 0.58% |
| 3% | 0 | 505/4878 = 10.35% | 322 of 508 | **183/4370 = 4.19%** ❌ | 11/2208 = 0.50% |
| 3% | 1 | 458/4832 = 9.48% | 286 of 468 | **172/4364 = 3.94%** ❌ | 13/2177 = 0.60% |
| 3% | 2 | 396/4656 = 8.51% | 267 of 417 | **129/4239 = 3.04%** ❌ | 13/2247 = 0.58% |

**Correction 2026-11-25 (flagged in the benchmarks documentation pass):** 5 of 6 refit totals match the benchmark run's checkpoints exactly. At 1%, seed 2, the refit accepts **3,626** vs the original **3,627**, with 72 errors in both. My earlier "all match exactly" compared rates rounded to four decimals, which hid the one-row gap.
- **Cause, as far as I've traced it:** not test-side encoding. Batch vs per-input test embeddings differ by ≤2.1e-7, and both give 3,626/72 (`reviews/sim/stagebc/tracer_seed2_cause.py`). The remaining difference is the training side: the original ran with 15 ONNX/BLAS threads, my refit with library defaults, and that shifts floating-point results enough to move one borderline input across the acceptance threshold.
- **Impact: none on any conclusion.** Errors are equal, so the extra accepted row is a correct answer. Seed-2 in-scope error is 25/3,504 or 25/3,505 (0.71% either way), under target, and OOS stays 47 wrong of 122–123 accepted. The table's scope split for that row is the refit's, accurate to ±1 row.

The other five refits are the same model as the checkpoints. **About two-thirds of TRACER's CLINC errors are OOS rows it answers as an in-scope intent.** That's the prior shift, and it's also what an unbounded deployment would do with "none of the above" traffic. **Without OOS, TRACER is still over target on 2/3 seeds at 1% and 3/3 at 3%.** So "3/3 over target" is accurate as reported, on the official test, but the in-scope-only version is the claim that's robust to the shift objection: "2/3 at 1%, 3/3 at 3%".

Stepdown on the same rows: in-scope 11–13 errors / ~2,200 accepted (0.5–0.6%). It accepts 3 OOS rows (all wrong) per seed.

### 1.4 Other stage-b observations
- **Stepdown's 3% budget is still unused on CLINC** (1% and 3% are identical, 40.25%), and on Banking77 it's +3 pp. This is the known round-3 guard-strictness item.
- **Stepdown CLINC coverage is 40.2% of all rows (49% of in-scope).** The old "53.6%" headline is stale; don't quote it. Stage a's 50 seeds gave 41.2%.
- Banking77: at 1% it's a coverage tie (TRACER 56.5% ± 9.7 vs 57.9% ± 1.6), and TRACER varies much more across seeds. At 3% TRACER covers more (83.5% vs 60.9%) at 2.6% real error, under target on 2/3 seeds. **We lose Banking77 at 3% on coverage. Say so.**
- Subset-to-full and unseen-class TRACER panels are 1 seed per row in the table: fine as diagnostics, not as a headline.

## 2. Stage c: unseen-class fallback failures

### 2.1 Which tier answers the never-seen inputs
Source: per-request records in `private-raw/*/unseen-class-*-stepdown.jsonl`. These are all runs where local coverage on the unseen set was >5%.

| Dataset | Held-out classes | Runs failing | Wrong answers from | Typical confusion |
|---|---|---|---|---|
| uci_products seed 0 | CPUs, **Fridge Freezers** | 5/5 sizes ≥3k | **code tier** (680–777 of 1,523) | Fridge Freezers → Fridges (573), → Freezers (158) |
| uci_products seeds 1–2 | Microwaves/Mobile Phones, CPUs/Mobile Phones | near-miss 93–95% | code tier (62–89) | Mobile Phones → Digital Cameras/TVs |
| sms_spam (all seeds) | **spam** (train = ham only) | 15/18 | code tier at ≥3k, model tier at 1k | spam → ham |
| uci_sentiment (all seeds) | **positive** (train = negative only) | 3 at 1,202 + 2 near-misses at 1k | code tier at 1,202; model tier at 1k | positive → negative |
| Banking77 seed 1, 3k, 3% | 16 of 77 | 1 (93.9%) | model tier (39/640) | — |
| CLINC150 seed 2, 3k, 3% | 31 of 151 | 1 (94.0%) | model tier (56/930) | — |

### 2.2 Bug: rules never abstain (core)
`runtime._cheap()` returns the `CodeTier` answer whenever there is one. Only `_predict_model` consults the `NoveltyGate`. `learn_rules` keeps any bigram or trigram with support ≥8 and train precision ≥98%. So a "fridge freezer" title that shares a brand or model n-gram with Fridges listings gets "Fridges", with no novelty check.
Exact-table hits are safe (the input was seen verbatim). On unseen-class tests, every code-tier answer is a **rule** hit, because test/train overlap is removed.
The certificate itself is valid. The code tier is certified on IID calibration data, and these are shifted inputs. But the README's unseen-category claim covers the whole cascade, and the rules are the weak link.

**Fix (blocker for the "~1% on new categories" claim):**
1. Run the novelty gate on **rule** hits too, the same `NoveltyGate.score` the model uses. An input that's novel falls through to the model tier, and then to the teacher. Exact hits stay ungated.
2. Re-certify the code tier on the gated rule set, so the IID bound still describes what ships.
3. Acceptance: uci_products seed 0 at 10k and full ≥95% fallback, and Banking77/CLINC IID coverage drop ≤1 pp at ε=1%. Also re-run my 500-seed sims (`sim_end_to_end.py`, iid / hot-ambiguous / near-ε) with violations ≤δ.
4. Optional: a `min_classes_per_rule`-style check. Drop a rule if its n-gram also appears often in another label's *neighbours* in embedding space. Try step 1 first; it's simpler.

### 2.3 Broken test: binary datasets (benchmarks), plus a product guard (core)
`benchmarks/run.py:98` holds out `ceil(0.2 × n_labels)` classes, which is 1 of 2 for sms_spam and uci_sentiment. `Random(seed+100)` happens to pick the same class for all three seeds (spam; positive), so these "3 seeds" are one scenario.
With a single training label, every n-gram has 100% precision (sms_spam at 3k builds thousands of "→ ham" rules). The teacher was never observed saying "spam". Spam and ham SMS aren't distributionally novel to each other in embedding space either.
No log-only method can pass this test. It measures "the logs never contained the other answer", which is a data-collection problem, not a routing one.
- **benchmarks:** skip `unseen-class` when fewer than 3 classes would remain in train, and report N/A. Draw distinct held-out sets per seed (or say there's only one).
- **core (should-fix, product guard):** `compile` should refuse a step with **one distinct output** ("all N logged outputs were 'ham'; nothing to learn; collect logs that include other answers"). It should warn when any label the user declares (or the schema allows) has zero rows. A real spam filter whose logs are 100% ham is exactly the case where a customer gets hurt.

### 2.4 Method limit: 3k-log near-misses
- Banking77 and CLINC150 miss by about 1 pp on 1 of 3 seeds, both at 3,000 logs and ε=3%, both from the model tier. At 1% and at every larger size they pass.
- With 3k logs Banking77 has about 39 training rows per class, so leave-one-out novelty ranks are noisy.
- The 95% is an empirical design target, not a certified quantity. 39/640 can't be told apart from 5% at this test size (one-sided binomial p≈0.12).
- **Recommendation:** no code change now. State "≥95% from ~10k logs; ~94% at 3k" in the docs. If the guard-strictness decision for round 3 loosens the gate at 3%, re-check this first.

## 3. GoEmotions

**Setup.** `benchmarks/datasets/extra.py` maps each comment's tag set to a sorted JSON string. This is a 740-way label powerset, and LICENSES.md says so honestly. 15.4% of test rows have more than one tag.

**Is the powerset what forces 0%?** No.
- At the first threshold tested, calibration accepted 344 rows at a 18.66% upper bound, so the highest-confidence region is far above 1–3%.
- Breaking `naive-0.9` errors down (top-confidence answers, 3 seeds): 27/45 errors involve multi-tag sets (all partial overlaps). But **single-tag rows alone are still 18/336 = 5.4% wrong.**
- The small model is 46% wrong on single-tag rows overall. GoEmotions' human labels are known to be noisy.

**What to do.**
- Single-label reframing would cut errors, but it wouldn't reach 1% (zero errors on ≥299 accepted) and likely not 3%.
- **benchmarks:** move GoEmotions out of the scored matrix into a "multi-label: not supported" note. If we want a multi-label data point, run per-tag binary steps (one step per emotion), which is what a customer would deploy. It's a Workstream C (structured outputs) task, not a core bug.
- Don't present "0% on GoEmotions" as a guard success or as a failure. It's an unsupported task shape plus noisy labels.

## 4. Action list
| Owner | Item | Severity |
|---|---|---|
| core | Novelty-gate rule hits; re-certify code tier; acceptance in §2.2 | **Blocker** for the new-category claim |
| core | Refuse one-label steps; warn on declared labels with zero rows | Should-fix |
| benchmarks | `unseen-class` N/A when fewer than 3 train classes; distinct held-out sets per seed | Should-fix (test) |
| benchmarks | GoEmotions out of the scored matrix; optional per-tag runs | Should-fix (test) |
| benchmarks | TRACER cap=all CLINC run (fairness) | Nice-to-have |
| Founder | Say "TRACER 0.3.3"; don't quote "53.6% CLINC"; concede Banking77 3% coverage | GTM |

## Appendix A: Stepdown numbers on `main` dc2acf0, recomputed from per-request records (2026-11-25)
Source: the benchmark run's private per-request records (`private-raw/r2-main-dc2acf0-{b,c}-*`), dataset labels as teacher, dev only. I recomputed each value from the raw rows: coverage = local answers / all test rows, error = disagreement with the teacher among local answers. The stage-b values match benchmarks' `accepted-error.md` exactly. The README and `docs/assets/hero-*.svg` cite this appendix.

**Full logs (stage b, 3 seeds):**

| Dataset | Logged calls | Test rows | ε | Answered locally, mean ± sd | Error on local answers, mean ± sd | Pooled errors / local answers | Seeds over ε |
|---|---:|---:|---:|---:|---:|---:|---:|
| Banking77 | 9,978 | 3,080 | 1% | 57.91% ± 1.63% | 0.88% ± 0.10% | 47 / 5,351 | 0/3 |
| Banking77 | 9,978 | 3,080 | 3% | 60.92% ± 0.95% | 1.19% ± 0.13% | 67 / 5,629 | 0/3 |
| CLINC150 | 15,080 | 5,500 | 1% | 40.25% ± 0.64% | 0.69% ± 0.05% | 46 / 6,641 | 0/3 |
| CLINC150 | 15,080 | 5,500 | 3% | 40.25% ± 0.64% | 0.69% ± 0.05% | 46 / 6,641 | 0/3 |

CLINC150's 40.25% is of all test rows, including 1,000 out-of-scope rows. Of the 4,500 in-scope rows, it answers about 49%.

**By log size (stage c matrix, answered locally per seed 0 / 1 / 2, in %):**

| Dataset | Logged calls | ε = 1% | ε = 3% |
|---|---:|---|---|
| Banking77 | 1,000 | 0 / 0 / 0 | 0 / 0 / 0 |
| Banking77 | 3,000 | 0 / 46.8 / 0 | 53.0 / 54.3 / 56.9 |
| Banking77 | 9,978 | 59.2 / 56.1 / 58.5 | 60.4 / 60.3 / 62.0 |
| CLINC150 | 1,000 | 0 / 0 / 0 | 0 / 0 / 0 |
| CLINC150 | 3,000 | 36.6 / 0 / 0 | 40.1 / 45.9 / 41.3 |
| CLINC150 | 10,000 | 44.3 / 0 / 39.5 | 45.5 / 0 / 41.9 |
| CLINC150 | 15,080 | 40.2 / 39.6 / 40.9 | 40.2 / 39.6 / 40.9 |

A 0 at 3k–10k is the "first fixed-sequence test fails" cliff (B1). At 1,000 logs nothing certifies on either dataset.

## Appendix B: uci_products held-out "Fridge Freezers", recomputed (2026-11-25)
Seed 0 holds out CPUs and Fridge Freezers. Here are the Fridge Freezers test rows only (915). Every local answer is wrong by construction, because the label never appears in the logs.

| Logged calls | ε | Fridge Freezers answered locally |
|---:|---:|---:|
| 3,000 | 3% | 679 / 915 = 74.2% |
| 10,000 | 1% | 732 / 915 = 80.0% |
| 18,423 (all) | 1% | 721 / 915 = 78.8% |

Across both held-out classes (1,523 rows), local answers are 44.6–51.0%. That is the "about half" in §2.1 and in the batch-1 README note.
